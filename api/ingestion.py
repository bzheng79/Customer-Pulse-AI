"""
Upstream Data Ingestion API
Provides flexible endpoints for receiving data from Slack, Gmail, Zoom, and other upstream sources.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
import uuid
import json

from models import CanonicalMessage

# Create router
router = APIRouter(prefix="/api/ingestion", tags=["Data Ingestion"])

# ============ Request Models ============

class UpstreamMessage(BaseModel):
    """
    Flexible message model for upstream data ingestion.
    Supports Slack, Gmail, Zoom, and custom data sources.
    """
    # Required fields
    message_id: str
    client_id: str
    content: str

    # Source identification
    source: str = "manual"  # slack, gmail, zoom, slack_thread, gmail_draft, zoom_transcript, manual, custom

    # Sender/Author info
    sender: Optional[str] = None
    sender_email: Optional[str] = None
    sender_type: Optional[str] = None  # user, bot, system, customer, agent

    # Timestamp
    timestamp: Optional[datetime] = None
    timestamp_iso: Optional[str] = None  # Alternative to timestamp field

    # Thread/Conversation info
    thread_id: Optional[str] = None
    channel_id: Optional[str] = None
    conversation_id: Optional[str] = None

    # Content details
    subject: Optional[str] = None  # For email
    content_type: Optional[str] = None  # text, html, markdown
    language: Optional[str] = None

    # Recipient info (for email/dm)
    recipients: Optional[List[str]] = None
    recipient_emails: Optional[List[str]] = None

    # Slack-specific fields
    slack_team_id: Optional[str] = None
    slack_channel_name: Optional[str] = None
    slack_user_name: Optional[str] = None
    slack_user_id: Optional[str] = None
    slack_message_ts: Optional[str] = None
    slack_thread_ts: Optional[str] = None
    slack_attachments: Optional[List[Dict]] = None
    slack_reactions: Optional[List[Dict]] = None

    # Gmail-specific fields
    gmail_message_id: Optional[str] = None
    gmail_thread_id: Optional[str] = None
    gmail_subject: Optional[str] = None
    gmail_labels: Optional[List[str]] = None
    gmail_from: Optional[str] = None
    gmail_to: Optional[List[str]] = None
    gmail_cc: Optional[List[str]] = None
    gmail_is_read: Optional[bool] = None
    gmail_starred: Optional[bool] = None

    # Zoom-specific fields
    zoom_meeting_id: Optional[str] = None
    zoom_meeting_topic: Optional[str] = None
    zoom_participants: Optional[List[Dict]] = None
    zoom_duration: Optional[int] = None
    zoom_recording_url: Optional[str] = None

    # Custom/Additional metadata
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    priority: Optional[str] = None  # high, normal, low
    sentiment_hints: Optional[Dict[str, Any]] = None  # Pre-analyzed sentiment data

    # Auto-processing flags
    auto_generate_pulse: bool = True  # Whether to trigger pulse generation after ingestion


class BatchMessageRequest(BaseModel):
    """Batch ingestion for multiple messages"""
    messages: List[UpstreamMessage]
    client_id: Optional[str] = None  # Optional: set client_id for all messages if not in each message
    auto_generate_pulse: bool = True


class IngestionResponse(BaseModel):
    """Response for ingestion operations"""
    status: str
    message: str
    ingested_count: int = 0
    duplicate_count: int = 0
    client_id: Optional[str] = None
    errors: Optional[List[Dict[str, str]]] = None


# ============ Helper Functions ============

def parse_source(source: str) -> str:
    """Map various source identifiers to canonical source"""
    source_map = {
        # Slack
        "slack": "slack",
        "slack_channel": "slack",
        "slack_dm": "slack",
        "slack_thread": "slack",
        "slack_app": "slack",
        # Gmail
        "gmail": "gmail",
        "google_mail": "gmail",
        "email": "gmail",
        "mail": "gmail",
        "gmail_draft": "gmail",
        "gmail_sent": "gmail",
        # Zoom
        "zoom": "zoom",
        "zoom_meeting": "zoom",
        "zoom_chat": "zoom",
        "zoom_transcript": "zoom",
        # Other
        "manual": "manual",
        "custom": "manual",
        "api": "manual",
    }
    return source_map.get(source.lower(), "manual")


def extract_timestamp(msg: UpstreamMessage) -> datetime:
    """Extract timestamp from message, with fallbacks"""
    if msg.timestamp:
        return msg.timestamp

    if msg.timestamp_iso:
        try:
            return datetime.fromisoformat(msg.timestamp_iso.replace('Z', '+00:00'))
        except:
            pass

    # Try Slack timestamp
    if msg.slack_message_ts:
        try:
            ts = float(msg.slack_message_ts)
            return datetime.fromtimestamp(ts)
        except:
            pass

    return datetime.now()


def build_metadata(msg: UpstreamMessage) -> Dict[str, Any]:
    """Build metadata dictionary from upstream message fields"""
    metadata = msg.metadata or {}

    # Add source-specific fields
    if msg.source in ["slack", "slack_channel", "slack_dm"]:
        metadata.update({
            "slack_team_id": msg.slack_team_id,
            "slack_channel_name": msg.slack_channel_name,
            "slack_user_name": msg.slack_user_name,
            "slack_user_id": msg.slack_user_id,
            "slack_message_ts": msg.slack_message_ts,
            "slack_thread_ts": msg.slack_thread_ts,
            "slack_attachments": msg.slack_attachments,
            "slack_reactions": msg.slack_reactions,
        })

    if msg.source == "gmail":
        metadata.update({
            "gmail_message_id": msg.gmail_message_id,
            "gmail_thread_id": msg.gmail_thread_id,
            "gmail_subject": msg.gmail_subject,
            "gmail_labels": msg.gmail_labels,
            "gmail_from": msg.gmail_from,
            "gmail_to": msg.gmail_to,
            "gmail_cc": msg.gmail_cc,
            "gmail_is_read": msg.gmail_is_read,
            "gmail_starred": msg.gmail_starred,
        })

    if msg.source == "zoom":
        metadata.update({
            "zoom_meeting_id": msg.zoom_meeting_id,
            "zoom_meeting_topic": msg.zoom_meeting_topic,
            "zoom_participants": msg.zoom_participants,
            "zoom_duration": msg.zoom_duration,
            "zoom_recording_url": msg.zoom_recording_url,
        })

    # Add common fields
    metadata.update({
        "subject": msg.subject,
        "content_type": msg.content_type,
        "language": msg.language,
        "sender_email": msg.sender_email,
        "sender_type": msg.sender_type,
        "recipients": msg.recipients,
        "recipient_emails": msg.recipient_emails,
        "channel_id": msg.channel_id,
        "conversation_id": msg.conversation_id,
        "tags": msg.tags,
        "priority": msg.priority,
        "sentiment_hints": msg.sentiment_hints,
    })

    # Clean up None values
    return {k: v for k, v in metadata.items() if v is not None}


# ============ API Endpoints ============

@router.post("/message", response_model=IngestionResponse)
async def ingest_single_message(
    msg: UpstreamMessage,
    auto_refresh: bool = True
):
    """
    Ingest a single message from upstream source.

    Supported sources: slack, gmail, zoom, manual, custom

    Example - Slack message:
    ```json
    {
        "message_id": "slack_1234567890.123456",
        "client_id": "acme_corp",
        "content": "Hey, we need to schedule a follow-up meeting",
        "source": "slack",
        "sender": "John Doe",
        "sender_email": "john@acme.com",
        "sender_type": "user",
        "timestamp_iso": "2026-03-12T10:30:00Z",
        "thread_id": "thread_123",
        "channel_id": "C0123456789",
        "slack_channel_name": "acme-support",
        "slack_user_name": "John Doe",
        "metadata": {"important": true}
    }
    ```

    Example - Gmail message:
    ```json
    {
        "message_id": "gmail_abc123",
        "client_id": "acme_corp",
        "content": "Follow-up on our discussion about the new features...",
        "source": "gmail",
        "sender": "Jane Smith",
        "sender_email": "jane@acme.com",
        "timestamp_iso": "2026-03-12T09:00:00Z",
        "subject": "RE: Feature Discussion",
        "gmail_message_id": "msg_123",
        "gmail_thread_id": "thread_456",
        "gmail_labels": ["INBOX", "IMPORTANT"],
        "gmail_from": "jane@acme.com",
        "gmail_to": ["team@ourcompany.com"]
    }
    ```

    Example - Zoom transcript:
    ```json
    {
        "message_id": "zoom_transcript_001",
        "client_id": "acme_corp",
        "content": "Meeting transcript text...",
        "source": "zoom",
        "sender": "Meeting Host",
        "timestamp_iso": "2026-03-11T14:00:00Z",
        "zoom_meeting_id": "123456789",
        "zoom_meeting_topic": "Quarterly Review",
        "zoom_participants": [
            {"name": "John Doe", "email": "john@acme.com", "role": "host"},
            {"name": "Jane Smith", "email": "jane@acme.com", "role": "participant"}
        ],
        "zoom_duration": 60
    }
    ```
    """
    try:
        # Import here to avoid circular imports
        from storage.db import insert_message, get_client_by_id
        from pipeline.summarizer_with_ai import build_client_pulse
        from storage.db import save_pulse

        # Parse source
        canonical_source = parse_source(msg.source)

        # Extract timestamp
        timestamp = extract_timestamp(msg)

        # Build metadata
        metadata = build_metadata(msg)

        # Create canonical message
        canonical = CanonicalMessage(
            message_id=msg.message_id,
            source=canonical_source,
            client_id=msg.client_id,
            timestamp=timestamp,
            sender=msg.sender or "Unknown",
            content_text=msg.content,
            thread_id=msg.thread_id,
            metadata=metadata
        )

        # Insert message
        inserted = insert_message(canonical)

        # Check if client exists
        client = get_client_by_id(msg.client_id)

        # Trigger pulse generation if requested
        pulse_generated = False
        if msg.auto_generate_pulse and auto_refresh and inserted and client:
            try:
                pulse = build_client_pulse(msg.client_id, force_refresh=True)
                if pulse:
                    save_pulse(pulse)
                    pulse_generated = True
            except Exception as e:
                print(f"Warning: Failed to generate pulse: {e}")

        if inserted:
            return IngestionResponse(
                status="success",
                message="Message ingested successfully",
                ingested_count=1,
                client_id=msg.client_id
            )
        else:
            return IngestionResponse(
                status="duplicate",
                message="Message already exists (duplicate)",
                duplicate_count=1,
                client_id=msg.client_id
            )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to ingest message: {str(e)}")


@router.post("/messages/batch", response_model=IngestionResponse)
async def ingest_batch_messages(request: BatchMessageRequest):
    """
    Ingest multiple messages in a single request.

    This is more efficient for bulk data imports.

    Example:
    ```json
    {
        "messages": [
            {
                "message_id": "msg_001",
                "client_id": "acme_corp",
                "content": "First message",
                "source": "slack",
                "sender": "User1"
            },
            {
                "message_id": "msg_002",
                "client_id": "acme_corp",
                "content": "Second message",
                "source": "slack",
                "sender": "User2"
            }
        ],
        "auto_generate_pulse": true
    }
    ```
    """
    try:
        from storage.db import insert_message, get_client_by_id
        from pipeline.summarizer_with_ai import build_client_pulse
        from storage.db import save_pulse

        ingested = 0
        duplicates = 0
        errors = []
        client_id = request.client_id

        for msg in request.messages:
            # Use batch client_id if not set in message
            if not msg.client_id and client_id:
                msg.client_id = client_id

            if not msg.client_id:
                errors.append({"message_id": msg.message_id, "error": "client_id is required"})
                continue

            try:
                canonical_source = parse_source(msg.source)
                timestamp = extract_timestamp(msg)
                metadata = build_metadata(msg)

                canonical = CanonicalMessage(
                    message_id=msg.message_id,
                    source=canonical_source,
                    client_id=msg.client_id,
                    timestamp=timestamp,
                    sender=msg.sender or "Unknown",
                    content_text=msg.content,
                    thread_id=msg.thread_id,
                    metadata=metadata
                )

                if insert_message(canonical):
                    ingested += 1
                else:
                    duplicates += 1

            except Exception as e:
                errors.append({"message_id": msg.message_id, "error": str(e)})

        # Generate pulse once after batch import
        pulse_generated = False
        if request.auto_generate_pulse and ingested > 0 and client_id:
            try:
                client = get_client_by_id(client_id)
                if client:
                    pulse = build_client_pulse(client_id, force_refresh=True)
                    if pulse:
                        save_pulse(pulse)
                        pulse_generated = True
            except Exception as e:
                print(f"Warning: Failed to generate pulse after batch: {e}")

        return IngestionResponse(
            status="completed",
            message=f"Batch ingestion completed: {ingested} new, {duplicates} duplicates",
            ingested_count=ingested,
            duplicate_count=duplicates,
            client_id=client_id,
            errors=errors if errors else None
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch ingestion failed: {str(e)}")


@router.post("/webhook/{source}")
async def receive_webhook(
    source: str,
    payload: Dict[str, Any],
    client_id: Optional[str] = None
):
    """
    Generic webhook endpoint for receiving data from various sources.

    The payload structure depends on the source type.

    Path parameter:
    - source: slack, gmail, zoom, or custom

    The API will attempt to extract message data from common webhook formats.

    Query parameter:
    - client_id: Optional client ID if not in payload
    """
    try:
        # Import here
        from storage.db import insert_message, get_client_by_id
        from pipeline.summarizer_with_ai import build_client_pulse
        from storage.db import save_pulse

        # Extract message data based on source
        content = ""
        sender = "Unknown"
        timestamp = datetime.now()
        thread_id = None
        message_id = None
        metadata = {}

        if source == "slack":
            # Slack webhook payload structure
            event = payload.get("event", {})
            content = event.get("text", "")
            message_id = event.get("ts", str(datetime.now().timestamp()))
            sender = event.get("user", "unknown")
            thread_id = event.get("thread_ts")
            metadata = {"slack_event": event}

        elif source == "gmail":
            # Gmail webhook payload structure
            content = payload.get("message", {}).get("raw", "")
            message_id = payload.get("message_id", str(uuid.uuid4()))
            metadata = {"gmail_payload": payload}

        elif source == "zoom":
            # Zoom webhook payload structure
            payload_data = payload.get("payload", {})
            meeting = payload_data.get("object", {}).get("meeting", {})
            content = str(payload_data)
            message_id = str(uuid.uuid4())
            metadata = {"zoom_payload": payload}

        else:
            # Custom source - try to extract common fields
            content = payload.get("content", payload.get("text", payload.get("message", "")))
            message_id = payload.get("message_id", str(uuid.uuid4()))
            sender = payload.get("sender", payload.get("author", "unknown"))
            metadata = payload

        # Get client_id
        if not client_id:
            client_id = payload.get("client_id")

        if not client_id:
            raise HTTPException(status_code=400, detail="client_id is required")

        # Create canonical message
        canonical = CanonicalMessage(
            message_id=message_id,
            source=parse_source(source),
            client_id=client_id,
            timestamp=timestamp,
            sender=sender,
            content_text=content,
            thread_id=thread_id,
            metadata=metadata
        )

        inserted = insert_message(canonical)

        # Generate pulse
        if inserted:
            try:
                client = get_client_by_id(client_id)
                if client:
                    pulse = build_client_pulse(client_id, force_refresh=True)
                    if pulse:
                        save_pulse(pulse)
            except:
                pass

        return {"status": "received", "message_id": message_id}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Webhook processing failed: {str(e)}")


@router.get("/schema")
async def get_ingestion_schema():
    """
    Get the JSON schema for the upstream message model.
    Useful for upstream systems to understand the expected format.
    """
    return {
        "title": "UpstreamMessage",
        "description": "Flexible message model for upstream data ingestion",
        "required": ["message_id", "client_id", "content"],
        "properties": {
            "message_id": {"type": "string", "description": "Unique identifier for the message"},
            "client_id": {"type": "string", "description": "Client identifier to associate the message with"},
            "content": {"type": "string", "description": "The message content/text"},
            "source": {
                "type": "string",
                "enum": ["slack", "gmail", "zoom", "manual", "custom"],
                "description": "Data source type"
            },
            "sender": {"type": "string", "description": "Name of the message sender"},
            "sender_email": {"type": "string", "description": "Email of the sender"},
            "sender_type": {
                "type": "string",
                "enum": ["user", "bot", "system", "customer", "agent"],
                "description": "Type of sender"
            },
            "timestamp": {"type": "string", "format": "date-time", "description": "Message timestamp"},
            "timestamp_iso": {"type": "string", "description": "ISO format timestamp alternative"},
            "thread_id": {"type": "string", "description": "Thread/conversation identifier"},
            "channel_id": {"type": "string", "description": "Channel identifier"},
            "conversation_id": {"type": "string", "description": "Conversation identifier"},
            "subject": {"type": "string", "description": "Subject line (for email)"},
            "content_type": {"type": "string", "enum": ["text", "html", "markdown"]},
            "language": {"type": "string", "description": "Language code"},
            "recipients": {"type": "array", "items": {"type": "string"}},
            "recipient_emails": {"type": "array", "items": {"type": "string"}},
            "metadata": {"type": "object", "description": "Additional custom metadata"},
            "tags": {"type": "array", "items": {"type": "string"}},
            "priority": {"type": "string", "enum": ["high", "normal", "low"]},
            "auto_generate_pulse": {"type": "boolean", "description": "Whether to trigger pulse generation"}
        }
    }
