import json
import re
from datetime import datetime, timedelta
from typing import List, Optional
from models import CanonicalMessage, ClientPulse, ActionItem
from storage.db import get_messages_for_client, get_latest_pulse

def extract_due_date(text: str) -> Optional[str]:
    """
    Extract due date from message text using simple pattern matching.
    Returns ISO format date string or None.
    """
    text_lower = text.lower()
    today = datetime.now().date()

    # Pattern: "by March", "by March 15", "by 3/15", "by 2026-03-15"
    patterns = [
        # "by March 15" or "by March 30"
        r'by\s+([a-z]+)\s+(\d{1,2})',
        # "by 3/15" or "by 03/15"
        r'by\s+(\d{1,2})/(\d{1,2})(?:\s*/(\d{2,4}))?',
        # "by 2026-03-15"
        r'by\s+(\d{4})-(\d{1,2})-(\d{1,2})',
        # "due March", "due March 15"
        r'due\s+([a-z]+)\s+(\d{1,2})',
        # "next week", "next monday"
        r'next\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
    ]

    month_map = {
        'january': 1, 'jan': 1,
        'february': 2, 'feb': 2,
        'march': 3, 'mar': 3,
        'april': 4, 'apr': 4,
        'may': 5,
        'june': 6, 'jun': 6,
        'july': 7, 'jul': 7,
        'august': 8, 'aug': 8,
        'september': 9, 'sep': 9, 'sept': 9,
        'october': 10, 'oct': 10,
        'november': 11, 'nov': 11,
        'december': 12, 'dec': 12,
    }

    day_map = {
        'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
        'friday': 4, 'saturday': 5, 'sunday': 6
    }

    for pattern in patterns[:3]:  # Check month/date patterns
        match = re.search(pattern, text_lower)
        if match:
            groups = match.groups()
            if len(groups) >= 2:
                # Try month + day pattern
                if groups[0].isalpha() and groups[1].isdigit():
                    month = month_map.get(groups[0])
                    if month:
                        day = int(groups[1])
                        year = today.year if month >= today.month else today.year + 1
                        return f"{year}-{month:02d}-{day:02d}"

                # Try mm/dd pattern
                elif groups[0].isdigit() and groups[1].isdigit():
                    month, day = int(groups[0]), int(groups[1])
                    year = int(groups[2]) + 2000 if groups[2] and len(groups[2]) == 2 else today.year
                    return f"{year}-{month:02d}-{day:02d}"

    # Check for "next week" pattern
    if 'next week' in text_lower:
        next_week = today + timedelta(days=7)
        return str(next_week)

    # Check for specific day of week
    for day_name, day_offset in day_map.items():
        if f'next {day_name}' in text_lower or f'by {day_name}' in text_lower:
            days_ahead = day_offset - today.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            next_day = today + timedelta(days=days_ahead)
            return str(next_day)

    return None

def mock_llm_summarize(messages: List[CanonicalMessage]) -> dict:
    """Sandbox Mock LLM"""
    if not messages:
        return {"summary": "No messages yet.", "risks": [], "action_items": [], "sentiment_score": 0.5, "source_stats": {}}

    client_id = messages[0].client_id
    all_text = " ".join(m.content_text.lower() for m in messages)
    all_text_raw = " ".join(m.content_text for m in messages)
    source_stats = {src: sum(1 for m in messages if m.source == src) for src in ["slack", "gmail", "zoom"]}

    summary = f"[{client_id}] Latest pulse: "
    risks = []
    action_items = []
    sentiment = 0.7

    # Extract due date from messages
    due_date = extract_due_date(all_text_raw)

    # Risk & Action Item Rules (can be expanded)
    if any(k in all_text for k in ["urgent", "blocked", "delay", "asap", "concern"]):
        risks.append("Delivery/integration blocked")
        sentiment = 0.3
        action_items.append({
            "task": "Escalate to engineering immediately",
            "owner": "Engineering Lead",
            "due_date": due_date,
            "status": "open"
        })

    if "budget" in all_text or "cut" in all_text:
        risks.append("Budget pressure mentioned")
        action_items.append({
            "task": "Propose revised timeline & pricing",
            "owner": "Sales",
            "due_date": due_date,
            "status": "open"
        })

    if "great" in all_text or "happy" in all_text or "progress" in all_text:
        sentiment = 0.9
        action_items.append({
            "task": "Confirm next demo timeline",
            "owner": "Sales",
            "due_date": due_date,
            "status": "open"
        })

    # Default at least 1 action item
    if not action_items:
        action_items.append({
            "task": "Schedule follow-up call",
            "owner": None,
            "due_date": due_date,
            "status": "open"
        })

    summary += " • ".join(m.content_text[:120] for m in messages[-3:])  # Take the most recent ones

    return {
        "summary": summary[:600],
        "risks": risks,
        "action_items": action_items,
        "sentiment_score": sentiment,
        "source_stats": source_stats
    }

def build_client_pulse(client_id: str, force_refresh: bool = False) -> Optional[ClientPulse]:
    """
    Build or retrieve ClientPulse for a client.

    If force_refresh is False (default), only regenerate if there are new messages
    since the last pulse was generated. This ensures deterministic output.
    If force_refresh is True, always regenerate (useful for manual refresh).
    """
    rows = get_messages_for_client(client_id)
    if not rows:
        return None

    messages = []
    latest_msg_time = None
    for row in rows:
        msg_time = datetime.fromisoformat(row.get("timestamp", datetime.now().isoformat()))
        if latest_msg_time is None or msg_time > latest_msg_time:
            latest_msg_time = msg_time
        messages.append(CanonicalMessage(
            message_id=row.get("id", "unknown"),
            source=row.get("source", "slack"),
            client_id=client_id,
            timestamp=msg_time,
            sender=row.get("sender", "Unknown"),
            content_text=row.get("content", ""),
            metadata=row.get("metadata", {})
        ))

    # Retrieve the last pulse
    previous_pulse = get_latest_pulse(client_id)

    # If not forcing refresh, check if there are new messages since last pulse
    if not force_refresh and previous_pulse:
        # If latest message is older or equal to last pulse update, return existing pulse
        if latest_msg_time and latest_msg_time <= previous_pulse.updated_at:
            print(f"  → {client_id}: No new messages, keeping existing pulse")
            return previous_pulse
        # If there ARE new messages but previous pulse exists, we need to regenerate
        print(f"  → {client_id}: New messages detected ({latest_msg_time} > {previous_pulse.updated_at}), regenerating pulse")

    output = mock_llm_summarize(messages)

    # Add IDs to action items
    action_items = output.get("action_items", [])
    for i, item in enumerate(action_items):
        if not item.get("id"):
            item["id"] = f"a{i+1}"

    pulse = ClientPulse(
        client_id=client_id,
        updated_at=datetime.now(),
        summary=output["summary"],
        risks=output["risks"],
        action_items=[ActionItem(**item) for item in action_items],
        sentiment_score=output["sentiment_score"],
        source_stats=output["source_stats"]
    )
    return pulse