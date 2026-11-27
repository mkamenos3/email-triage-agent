"""Sort emails into Needs attention / Good to note / Marketing.

Two interchangeable classifiers:
- ClaudeClassifier: one structured-output call to Claude per batch (the real agent).
- RuleClassifier: keyword rules, no API key needed (offline demo + CI tests).
"""
from __future__ import annotations

import json
import re

from .models import Category, Email, TriageBatch, Triaged

SYSTEM_PROMPT = """You triage a person's inbox into exactly three groups:

- needs_attention: a real person is waiting on a reply; deadlines; bills or payments due;
  interviews or job offers; security alerts or account problems (storage full, verification
  needed, suspicious sign-in); anything with a consequence if ignored.
- good_to_note: worth knowing but no action needed: confirmations, receipts, rejections,
  job alerts, status updates, policy/terms changes.
- marketing: promotions, newsletters, sales, cold outreach, social notifications.

For every email return its id, category, a one-line summary (who · what · deadline if any,
max ~15 words) and a deadline as an ISO date if one is stated. Return every email exactly once.
"""


def _format_emails(emails: list[Email]) -> str:
    return "\n\n".join(
        f"<email id=\"{e.id}\">\nFrom: {e.sender}\nSubject: {e.subject}\nReceived: {e.received_at}\n{e.snippet}\n</email>"
        for e in emails
    )


class ClaudeClassifier:
    def __init__(self, model: str = "claude-opus-5-5", effort: str = "low", learned_rules: list[str] | None = None):
        import anthropic

        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY (or an `ant auth login` profile)
        self.model = model
        self.effort = effort
        self.learned_rules = learned_rules or []

    def classify(self, emails: list[Email]) -> list[Triaged]:
        if not emails:
            return []
        system = SYSTEM_PROMPT
        if self.learned_rules:
            # Feedback from the user, learned over time (see memory.py).
            system += "\nRules learned from the user's feedback (these override the defaults):\n" + "\n".join(
                f"- {rule}" for rule in self.learned_rules
            )

        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            system=system,
            messages=[{"role": "user", "content": "Triage these emails:\n\n" + _format_emails(emails)}],
            output_config={
                "effort": self.effort,  # sorting is a simple task; low effort keeps it fast and cheap
                "format": {"type": "json_schema", "schema": TriageBatch.model_json_schema()},
            },
            # If a request is declined by a safety classifier, retry it on a fallback model automatically.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if response.stop_reason == "refusal":
            raise RuntimeError(f"Claude declined to triage this batch: {response.stop_details}")
        if response.stop_reason == "max_tokens":
            raise RuntimeError("Response was cut off; triage a smaller batch.")

        text = next(block.text for block in response.content if block.type == "text")
        batch = TriageBatch.model_validate(json.loads(text))

        # Anything the model skipped falls back to the rules, so no email is ever dropped.
        seen = {r.id for r in batch.results}
        missing = [e for e in emails if e.id not in seen]
        return batch.results + RuleClassifier().classify(missing)


class RuleClassifier:
    """Keyword rules. Good enough for a demo; the Claude classifier is the real thing."""

    ATTENTION = re.compile(
        r"interview|offer|salary|deadline|due|invoice|payment|verify|verification|security|"
        r"sign-in|storage|reminder|action required|complete your|kyc|closes|urgent",
        re.I,
    )
    MARKETING = re.compile(
        r"% off|sale|black friday|deal|newsletter|discount|voucher|promo|unsubscribe|weekly digest|we miss you",
        re.I,
    )

    def __init__(self, learned_rules: list[str] | None = None):
        self.learned_rules = learned_rules or []

    def classify(self, emails: list[Email]) -> list[Triaged]:
        out = []
        for e in emails:
            text = f"{e.subject} {e.snippet}"
            if self.MARKETING.search(text):
                cat = Category.MARKETING
            elif self.ATTENTION.search(text):
                cat = Category.NEEDS_ATTENTION
            else:
                cat = Category.GOOD_TO_NOTE
            sender = re.sub(r"\s*<.*?>", "", e.sender).strip() or e.sender
            out.append(Triaged(id=e.id, category=cat, summary=f"{sender} · {e.subject}"))
        return out
