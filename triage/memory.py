"""The self-improving part: a small JSON memory the agent reads and updates every run.

- open_items: Needs-attention items carried over until the user marks them done.
- rules: plain-English rules learned from the user's feedback, fed into the prompt.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .models import Category, Triaged


class Memory:
    def __init__(self, path: str | Path = "state.json"):
        self.path = Path(path)
        data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.open_items: dict[str, dict] = data.get("open_items", {})
        self.rules: list[str] = data.get("rules", [])
        self.log: list[dict] = data.get("log", [])

    def save(self) -> None:
        self.path.write_text(
            json.dumps({"open_items": self.open_items, "rules": self.rules, "log": self.log}, indent=2),
            encoding="utf-8",
        )

    def track(self, results: list[Triaged]) -> list[Triaged]:
        """Add new Needs-attention items; return older ones that are still open."""
        new_ids = {r.id for r in results}
        carried = [Triaged(**item) for key, item in self.open_items.items() if key not in new_ids]
        for r in results:
            if r.category == Category.NEEDS_ATTENTION:
                self.open_items[r.id] = r.model_dump(mode="json")
        return carried

    def resolve(self, item_id: str) -> bool:
        return self.open_items.pop(item_id, None) is not None

    def add_rule(self, rule: str) -> None:
        self.rules.append(rule)
        self.log.append({"at": datetime.now(timezone.utc).isoformat(), "rule": rule})
