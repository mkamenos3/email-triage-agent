"""Command line entry point.

    python -m triage run --offline          # demo: sample inbox, keyword rules, no API key
    python -m triage run                    # sample inbox, sorted by Claude
    python -m triage run --source gmail     # your real inbox (read-only)
    python -m triage done <email-id>        # mark a Needs-attention item as handled
    python -m triage teach "Emails from my brother are Good to note"
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import yaml

from . import brief, sources
from .classifier import ClaudeClassifier, RuleClassifier
from .memory import Memory


def _config(path: str) -> dict:
    p = Path(path)
    return yaml.safe_load(p.read_text()) if p.exists() else {}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="triage", description="Sort an inbox into a short brief.")
    parser.add_argument("--config", default="config.yaml")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="triage the inbox and print a brief")
    run.add_argument("--source", choices=["sample", "gmail"], default="sample")
    run.add_argument("--offline", action="store_true", help="use keyword rules instead of Claude")
    run.add_argument("--out", help="also write the brief to this Markdown file")

    done = sub.add_parser("done", help="mark a Needs-attention item as handled")
    done.add_argument("email_id")

    teach = sub.add_parser("teach", help="teach the agent a sorting rule in plain English")
    teach.add_argument("rule")

    args = parser.parse_args(argv)
    cfg = _config(args.config)
    memory = Memory(cfg.get("state_file", "state.json"))

    if args.cmd == "done":
        print("Marked as handled." if memory.resolve(args.email_id) else "No open item with that id.")
    elif args.cmd == "teach":
        memory.add_rule(args.rule)
        print(f"Learned: {args.rule}")
    else:
        if args.source == "gmail":
            emails = sources.load_gmail(hours=cfg.get("lookback_hours", 24))
        else:
            emails = sources.load_sample(cfg.get("sample_file", "data/sample_inbox.json"))

        if args.offline:
            classifier = RuleClassifier(memory.rules)
        else:
            classifier = ClaudeClassifier(
                model=cfg.get("model", "claude-opus-5-5"), effort=cfg.get("effort", "low"), learned_rules=memory.rules
            )
        results = classifier.classify(emails)
        carried = memory.track(results)
        text = brief.render(results, carried, emails, datetime.now())
        print(text)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")

    memory.save()


if __name__ == "__main__":
    main()
