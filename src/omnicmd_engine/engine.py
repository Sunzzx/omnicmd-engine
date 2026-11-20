"""OmniCmd fuzzy action graph engine with category filters and execution."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional


class CommandAction:
    def __init__(
        self,
        id: str,
        title: str,
        category: str,
        handler: Optional[Callable[[], Any]] = None,
        keys: Optional[str] = None,
        keywords: Optional[List[str]] = None,
    ):
        self.id = id
        self.title = title
        self.category = category
        self.handler = handler or (lambda: True)
        self.keys = keys
        self.keywords = [k.lower() for k in (keywords or [])]

    def execute(self) -> Any:
        return self.handler()


class OmniCmdEngine:
    def __init__(self) -> None:
        self._actions: Dict[str, CommandAction] = {}

    def register(self, action: CommandAction) -> None:
        self._actions[action.id] = action

    def unregister(self, action_id: str) -> bool:
        return self._actions.pop(action_id, None) is not None

    def get(self, action_id: str) -> Optional[CommandAction]:
        return self._actions.get(action_id)

    def execute(self, action_id: str) -> Any:
        action = self._actions.get(action_id)
        if action is None:
            raise KeyError(f"unknown action: {action_id}")
        return action.execute()

    def categories(self) -> List[str]:
        return sorted({a.category for a in self._actions.values()})

    def _score(self, query: str, action: CommandAction) -> float:
        q = query.lower().strip()
        if not q:
            return 1.0
        t = action.title.lower()
        blob = " ".join([t, action.category.lower(), " ".join(action.keywords), (action.keys or "").lower()])
        if q == t or q == action.id.lower():
            return 100.0
        if t.startswith(q) or action.id.lower().startswith(q):
            return 50.0 + (len(q) / max(len(t), 1)) * 10
        if q in t or q in blob:
            return 20.0 + (len(q) / max(len(blob), 1)) * 10
        # subsequence fuzzy
        idx = 0
        matched = 0
        for ch in q:
            pos = t.find(ch, idx)
            if pos != -1:
                matched += 1
                idx = pos + 1
        if matched == len(q) and matched > 0:
            return 10.0 + (matched / max(len(t), 1)) * 5
        # token overlap on keywords
        q_tokens = set(q.split())
        kw = set(action.keywords) | set(t.split())
        overlap = len(q_tokens & kw)
        if overlap:
            return 5.0 + overlap * 2.0
        return 0.0

    def search(
        self,
        query: str,
        *,
        category: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for a in self._actions.values():
            if category is not None and a.category != category:
                continue
            score = self._score(query, a)
            if score > 0:
                results.append(
                    {
                        "id": a.id,
                        "title": a.title,
                        "score": round(score, 2),
                        "category": a.category,
                        "keys": a.keys,
                    }
                )
        results.sort(key=lambda x: (-x["score"], x["title"]))
        if limit is not None:
            results = results[: max(0, limit)]
        return results
