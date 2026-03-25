"""
AI-Enhanced Summarizer Module

This module contains the real LLM-based summarization logic.
The mock version is preserved in summarizer.py for sandbox/demo purposes.

Usage:
- Set USE_REAL_LLM = True in config to use real AI
- Set USE_REAL_LLM = False to use mock/sandbox mode
- Configure MINIMAX_API_KEY in config.py
"""

import json
from datetime import datetime, timedelta
from typing import List, Optional
from models import CanonicalMessage, ClientPulse, ActionItem
from storage.db import get_messages_for_client, get_latest_pulse
from config import USE_REAL_LLM, MINIMAX_API_KEY, MINIMAX_MODEL

# Import the mock function for fallback
from pipeline.summarizer import mock_llm_summarize, extract_due_date


def call_llm_api(messages: List[CanonicalMessage]) -> dict:
    """
    Call MiniMax LLM API to summarize customer messages.

    Returns a dict with:
    - summary: Brief summary (2-3 sentences)
    - risks: List of key risks
    - action_items: List of action items with task, owner, due_date, status
    - sentiment_score: 0.0 to 1.0
    """
    from openai import OpenAI

    # Check if API key is configured
    api_key = MINIMAX_API_KEY
    if not api_key or api_key == "your-api-key-here":
        raise ValueError(
            "MiniMax API key not configured. "
            "Please set MINIMAX_API_KEY in config.py"
        )

    # Initialize client
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.minimaxi.com/v1"
    )

    # Prepare messages for the LLM
    client_id = messages[0].client_id if messages else "Unknown"
    message_texts = "\n".join([
        "[%s] %s: %s" % (m.source.upper(), m.sender, m.content_text)
        for m in messages
    ])

    # Build prompt
    system_prompt = """You are a professional Customer Success Manager assistant. Your task is to analyze customer messages and extract information in JSON format.

Please analyze the following customer messages and return JSON format:
{
    "summary": "2-3 sentence summary in English",
    "risks": ["risk1", "risk2"],
    "action_items": [{"task": "task description", "owner": "owner name", "due_date": "YYYY-MM-DD or null", "status": "open"}],
    "sentiment_score": score between 0.0-1.0
}

Notes:
- If no risks found, return empty array []
- If no due date, return null
- sentiment_score: 0.0 = very negative, 1.0 = very positive
- ALWAYS respond in ENGLISH"""

    user_prompt = f"Client: {client_id}\n\nMessages:\n{message_texts}"

    # Call API
    response = client.chat.completions.create(
        model=MINIMAX_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.7,
        max_completion_tokens=2048
    )

    # Parse response
    result_text = response.choices[0].message.content
    print(f"LLM response: {result_text[:200]}...")  # Debug log

    # Try to parse JSON from response
    # Sometimes the model returns text with JSON markers
    try:
        # Try direct JSON parse first
        return json.loads(result_text)
    except json.JSONDecodeError:
        # Try to extract JSON from text
        import re
        json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        else:
            raise ValueError(f"Could not parse JSON from LLM response: {result_text[:200]}")


def llm_summarize(messages: List[CanonicalMessage]) -> dict:
    """
    Main summarization function that delegates to either:
    - Real LLM API (if USE_REAL_LLM = True)
    - Mock sandbox (if USE_REAL_LLM = False or API fails)
    """
    if not messages:
        return {
            "summary": "No messages yet.",
            "risks": [],
            "action_items": [],
            "sentiment_score": 0.5,
            "source_stats": {}
        }

    if not USE_REAL_LLM:
        # Use sandbox/mock mode
        return mock_llm_summarize(messages)

    try:
        # Try real LLM
        return call_llm_api(messages)
    except NotImplementedError:
        # API not configured, fall back to mock
        print("⚠️ LLM API not configured, using mock mode")
        return mock_llm_summarize(messages)
    except Exception as e:
        # API call failed, fall back to mock
        print(f"⚠️ LLM API error: {e}, using mock mode")
        return mock_llm_summarize(messages)


def build_client_pulse(client_id: str, use_llm: bool = None, force_refresh: bool = False) -> Optional[ClientPulse]:
    """
    Build a ClientPulse for the given client.

    Args:
        client_id: The client identifier
        use_llm: If True, force use of real LLM.
                 If False, force use of mock.
                 If None, use config USE_REAL_LLM setting.
        force_refresh: If False (default), only regenerate if there are new messages
                       since the last pulse. This ensures consistent/deterministic output.
                       If True, always regenerate (for manual refresh).

    Returns:
        ClientPulse object or None if no messages found
    """
    # Use the new dict-based get_messages_for_client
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
        print(f"  → {client_id}: New messages detected, regenerating pulse")

    # Determine which summarizer to use
    if use_llm is None:
        use_llm = USE_REAL_LLM

    # Get source stats
    source_stats = {src: sum(1 for m in messages if m.source == src) for src in ["slack", "gmail", "zoom"]}

    # Call appropriate summarizer
    if use_llm:
        try:
            output = llm_summarize(messages)
        except Exception as e:
            print(f"LLM call failed: {e}, falling back to mock")
            output = mock_llm_summarize(messages)
    else:
        output = mock_llm_summarize(messages)

    # Ensure source_stats is included
    if "source_stats" not in output:
        output["source_stats"] = source_stats

    # Add IDs to action items if not present
    action_items = output.get("action_items", [])
    for i, item in enumerate(action_items):
        if not item.get("id"):
            item["id"] = f"a{i+1}"

    pulse = ClientPulse(
        client_id=client_id,
        updated_at=datetime.now(),
        summary=output["summary"],
        risks=output.get("risks", []),
        action_items=[ActionItem(**item) for item in action_items],
        sentiment_score=output.get("sentiment_score", 0.5),
        source_stats=output.get("source_stats", source_stats)
    )
    return pulse
