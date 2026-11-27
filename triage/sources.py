"""Where emails come from: a local JSON file (demo) or a Gmail inbox."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .models import Email


def load_sample(path: str | Path) -> list[Email]:
    """Load emails from a JSON file. Used for the demo and tests."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Email(**item) for item in data]


def load_gmail(hours: int = 24, credentials_dir: str | Path = ".") -> list[Email]:
    """Fetch inbox emails from the last `hours` hours via the Gmail API (read-only scope).

    Setup: create an OAuth client in Google Cloud, download `credentials.json`
    into `credentials_dir`. The first run opens a browser to consent and saves `token.json`.
    """
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    scopes = ["https://www.googleapis.com/auth/gmail.readonly"]
    creds_dir = Path(credentials_dir)
    token_path = creds_dir / "token.json"
    creds = Credentials.from_authorized_user_file(token_path, scopes) if token_path.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(creds_dir / "credentials.json", scopes)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    after = int((datetime.now(timezone.utc) - timedelta(hours=hours)).timestamp())
    listing = service.users().messages().list(userId="me", q=f"in:inbox after:{after}", maxResults=100).execute()

    emails: list[Email] = []
    for ref in listing.get("messages", []):
        msg = service.users().messages().get(
            userId="me", id=ref["id"], format="metadata", metadataHeaders=["From", "Subject"]
        ).execute()
        headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
        emails.append(
            Email(
                id=msg["id"],
                thread_id=msg["threadId"],
                sender=headers.get("From", ""),
                subject=headers.get("Subject", ""),
                snippet=msg.get("snippet", ""),
                received_at=datetime.fromtimestamp(int(msg["internalDate"]) / 1000, timezone.utc).isoformat(),
            )
        )
    return emails
