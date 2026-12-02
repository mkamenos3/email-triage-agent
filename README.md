# 📬 Email Triage Agent

An AI agent that reads an inbox twice a day and turns it into a short brief:
**🔴 Needs attention · 🟡 Good to note · ⚪ Marketing**. It carries unresolved items forward until they're handled, and learns new sorting rules from plain-English feedback.

![tests](https://github.com/mkamenos3/email-triage-agent/actions/workflows/ci.yml/badge.svg)

## The problem
A busy professional gets 30–60 emails a day. Most are promotions, receipts and notifications, and the few that matter (an offer waiting on a reply, a verification deadline, a full mailbox) get buried. Scanning the whole inbox to find them takes 20–30 minutes a day, and things still slip.

## The solution
A scheduled agent that:
1. **Reads** the last 24 hours of mail (Gmail, read-only access).
2. **Sorts** every email into three groups with one structured call to Claude, with a one-line summary and any deadline it finds.
3. **Remembers** open items: anything in *Needs attention* stays on every brief, marked *(still open)*, until you mark it done.
4. **Learns**: tell it `"Emails from my brother are Good to note"` and that rule is added to every future run.
5. **Never sends anything.** It only reads and reports.

## Demo
Runs on a fake sample inbox, with no API key needed:

```bash
pip install -r requirements.txt
python -m triage run --offline
```

```
# 📬 Email brief · Fri 27 Nov, morning

## 🔴 Needs attention
- Sarah Lee · Offer follow-up: salary expectations
- Contoso Bank · Action required: verify your identity
- Cloud Storage · Your storage is full
- Jordan (brother) · Fwd: legal action sign-up closes 4 December
- Account Security · Security alert: new sign-in on Windows

## 🟡 Good to note
- Jobs Board · Your application was sent to Fabrikam
- Tailspin Talent · Thank you for your interest
- TV Plus · Debit order collection update
- App Store · Your receipt

## ⚪ Marketing (3)
Mega Shoes, Streamly, Growth Bot
```

`--offline` uses simple keyword rules. With Claude (below), the summaries are written for you and deadlines are pulled out, e.g. *"Sarah Lee (Northwind HR) · wants your salary expectations · due 2026-11-28"*.

## Impact
| | Before | After |
|---|---|---|
| Time to find what matters | ~20–30 min/day scanning | ~2 min reading a brief |
| Missed follow-ups | Buried under promos | Carried forward until done |
| Marketing noise | Read one by one | One line with a count |

*Rough estimates for a typical 30–60 email/day inbox. Your numbers will vary.*

## How it works
```
Gmail (read-only) ──▶ sources.py ──▶ classifier.py ──▶ memory.py ──▶ brief.py ──▶ Markdown brief
                                       │  Claude, one call,      │ open items +
                                       │  structured JSON output │ learned rules
                                       └─ or keyword rules (--offline)
```
- **One API call per run.** The whole batch goes to Claude with a JSON schema, so the output is always valid and every email gets exactly one category. If the model skips one, it falls back to the rules, so nothing is dropped.
- **Low effort setting.** Sorting is a simple task, so the model runs at `effort: low` to keep it fast and cheap.
- **Feedback as rules, not retraining.** Learned rules are plain sentences added to the prompt, so they're easy to inspect, edit or delete in `state.json`.

## Run it on your own inbox
```bash
cp config.example.yaml config.yaml
cp .env.example .env            # add your ANTHROPIC_API_KEY
python -m triage run            # sample inbox, sorted by Claude
python -m triage run --source gmail --out brief.md
```
For Gmail: create an OAuth client in Google Cloud (Desktop app, Gmail API enabled), save it as `credentials.json` in the project folder, and approve read-only access on the first run.

Other commands:
```bash
python -m triage done <email-id>                         # mark an item as handled
python -m triage teach "Job alert emails are Marketing"  # add a sorting rule
```
To run it at 9:00 and 16:00, add a cron job (`0 9,16 * * *`) or a scheduled task that calls `python -m triage run --source gmail`.

## Tests
```bash
pytest -q
```

## What I'd add next
- Push the brief to Slack, WhatsApp or a phone notification.
- Learn rules automatically from which items get marked done or ignored.
- Draft replies on request, in the user's own writing style.

## Built with
Python · [Claude API](https://docs.claude.com) (structured outputs) · Gmail API · Pydantic

---
Built by Marcos Kamenos. Open to AI consulting and automation roles.
