"""Render the triage results as a short Markdown brief."""
from __future__ import annotations

from collections import Counter
from datetime import datetime

from .models import Category, Email, Triaged


def render(results: list[Triaged], carried: list[Triaged], emails: list[Email], now: datetime) -> str:
    by_id = {e.id: e for e in emails}
    period = "morning" if now.hour < 12 else "afternoon"
    lines = [f"# 📬 Email brief · {now:%a %d %b}, {period}", ""]

    attention = [r for r in results if r.category == Category.NEEDS_ATTENTION]
    lines.append("## 🔴 Needs attention")
    for r in attention:
        due = f" · due {r.deadline}" if r.deadline else ""
        lines.append(f"- {r.summary}{due}")
    for r in carried:
        lines.append(f"- {r.summary} *(still open)*")
    if not attention and not carried:
        lines.append("- Nothing. Inbox zero on what matters.")

    lines += ["", "## 🟡 Good to note"]
    notes = [r for r in results if r.category == Category.GOOD_TO_NOTE]
    lines += [f"- {r.summary}" for r in notes] or ["- Nothing new."]

    marketing = [r for r in results if r.category == Category.MARKETING]
    senders = Counter(by_id[r.id].sender.split("<")[0].strip() for r in marketing if r.id in by_id)
    lines += ["", f"## ⚪ Marketing ({len(marketing)})"]
    if senders:
        lines.append(", ".join(senders))
    return "\n".join(lines) + "\n"
