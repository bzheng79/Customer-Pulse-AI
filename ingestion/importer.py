import json
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from models import CanonicalMessage
from .client_resolver import resolve_client

DATA_DIR = Path(__file__).parent.parent / "data/sandbox"

def load_slack() -> List[CanonicalMessage]:
    path = DATA_DIR / "slack_export.json"
    if not path.exists():
        print("⚠️ slack_export.json not found, skipping")
        return []
    with open(path, encoding="utf-8") as f:
        raw_list = json.load(f)
    return _to_canonical(raw_list, "slack")

def load_gmail() -> List[CanonicalMessage]:
    path = DATA_DIR / "gmail_threads.csv"
    if not path.exists():
        print("⚠️ gmail_threads.csv not found, skipping")
        return []
    messages = []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                msg = {
                    "message_id": row["message_id"],
                    "timestamp": row["date"],
                    "sender": row["from"],
                    "content_text": row["body"],
                    "metadata": {"subject": row["subject"]}
                }
                client_id = resolve_client(row, "gmail")
                if client_id:
                    messages.append(_make_canonical(msg, "gmail", client_id))
                else:
                    print(f"⚠️ Skipped Gmail message {row['message_id']} (unknown client)")
            except Exception as e:
                print(f"⚠️ Skipped malformed Gmail row: {e}")
    return messages

def load_zoom() -> List[CanonicalMessage]:
    zoom_dir = DATA_DIR / "zoom_transcripts"
    if not zoom_dir.exists():
        print("⚠️ zoom_transcripts folder not found, skipping")
        return []
    messages = []
    for txt_file in zoom_dir.glob("*.txt"):
        try:
            content = txt_file.read_text(encoding="utf-8").strip()
            filename_hint = txt_file.stem.lower()
            raw = {"content_text": content, "filename_hint": filename_hint}
            client_id = resolve_client(raw, "zoom")
            if client_id:
                msg = {
                    "message_id": f"z_{txt_file.stem}",
                    "timestamp": datetime.now().isoformat(),  
                    "sender": "Zoom Transcript",
                    "content_text": content,
                    "metadata": {"filename": txt_file.name}
                }
                messages.append(_make_canonical(msg, "zoom", client_id))
            else:
                print(f"⚠️ Skipped Zoom file {txt_file.name} (unknown client)")
        except Exception as e:
            print(f"⚠️ Skipped Zoom file {txt_file.name}: {e}")
    return messages

def _make_canonical(raw: dict, source: str, client_id: str) -> CanonicalMessage:
    # Handle different timestamp formats
    ts = raw["timestamp"]
    try:
        # Try ISO format first
        timestamp = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        try:
            # Try format with space instead of T
            timestamp = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            # Fallback to current time
            timestamp = datetime.now()
    return CanonicalMessage(
        message_id=raw["message_id"],
        source=source,
        client_id=client_id,
        timestamp=timestamp,
        sender=raw["sender"],
        content_text=raw["content_text"],
        metadata=raw.get("metadata", {})
    )

def _to_canonical(raw_list: list, source: str) -> List[CanonicalMessage]:
    result = []
    for raw in raw_list:
        try:
            client_id = resolve_client(raw, source)
            if client_id:
                result.append(_make_canonical(raw, source, client_id))
            else:
                print(f"⚠️ Skipped {source} message {raw.get('message_id')} (unknown client)")
        except Exception as e:
            print(f"⚠️ Skipped malformed {source} message: {e}")
    return result

def import_all() -> List[CanonicalMessage]:
    all_messages = []
    all_messages.extend(load_slack())
    all_messages.extend(load_gmail())
    all_messages.extend(load_zoom())
    return all_messages