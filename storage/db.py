import sqlite3
import json
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

from config import DB_PATH
from models import CanonicalMessage, ClientPulse, Client, ClientTier, RiskLevel


def _serialize_action_item(item):
    """Convert action item to dict, handling date serialization."""
    data = item.model_dump() if hasattr(item, 'model_dump') else item
    if isinstance(data, dict):
        if data.get('due_date') and isinstance(data['due_date'], (date, datetime)):
            data['due_date'] = str(data['due_date'])
    return data


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.executescript('''
        -- Original message (deduplicated)
        CREATE TABLE IF NOT EXISTS messages (
            message_id TEXT PRIMARY KEY,
            client_id TEXT,
            source TEXT,
            timestamp TEXT,
            sender TEXT,
            content_text TEXT,
            thread_id TEXT,
            metadata TEXT
        );

        -- Client list (Design Doc v2 - Extended)
        CREATE TABLE IF NOT EXISTS clients (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            owner TEXT,
            tier TEXT DEFAULT 'Growth',
            risk TEXT DEFAULT 'low',
            sentiment_score REAL DEFAULT 0.5,
            last_contact TEXT,
            open_actions INTEGER DEFAULT 0,
            archived INTEGER DEFAULT 0,
            keywords TEXT,
            last_ingested_at TEXT,
            last_pulse_at TEXT
        );

        -- Current newest Pulse
        CREATE TABLE IF NOT EXISTS pulse (
            client_id TEXT PRIMARY KEY,
            updated_at TEXT,
            summary TEXT,
            risks TEXT,
            action_items TEXT,
            sentiment_score REAL,
            internal_notes TEXT,
            source_stats TEXT
        );

        -- Historical records (for trend and rollback)
        CREATE TABLE IF NOT EXISTS pulse_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT,
            updated_at TEXT,
            pulse_json TEXT
        );

        -- Pipeline run logs
        CREATE TABLE IF NOT EXISTS run_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_at TEXT,
            status TEXT,
            messages_processed INTEGER,
            clients_updated TEXT,
            error_message TEXT
        );

        -- Sentiment trend data (Design Doc v2)
        CREATE TABLE IF NOT EXISTS sentiment_trend (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT,
            date TEXT,
            score REAL
        );
    ''')
    conn.commit()
    conn.close()
    print(f"✅ DB initialized: {DB_PATH}")

def get_connection():
    return sqlite3.connect(DB_PATH)

# ============ Message Functions ============

def insert_message(msg: CanonicalMessage) -> bool:
    """Return True to indicate true insertion (new message)"""
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT OR IGNORE INTO messages
            (message_id, client_id, source, timestamp, sender, content_text, thread_id, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            msg.message_id,
            msg.client_id,
            msg.source,
            msg.timestamp.isoformat(),
            msg.sender,
            msg.content_text,
            msg.thread_id,
            json.dumps(msg.metadata)
        ))
        inserted = c.rowcount > 0
        if inserted:
            c.execute('''
                INSERT OR REPLACE INTO clients (id, name, last_ingested_at)
                VALUES (?, ?, ?)
            ''', (msg.client_id, msg.client_id, datetime.now().isoformat()))
        conn.commit()
        return inserted
    finally:
        conn.close()

def get_messages_for_client(client_id: str) -> List[Dict[str, Any]]:
    """Return all messages of a customer"""
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        SELECT message_id, source, timestamp, sender, content_text, metadata, thread_id
        FROM messages WHERE client_id = ? ORDER BY timestamp DESC
    ''', (client_id,))
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": row[0],
            "source": row[1],
            "timestamp": row[2],
            "sender": row[3],
            "content": row[4],
            "metadata": json.loads(row[5]) if row[5] else {},
            "threadId": row[6]
        }
        for row in rows
    ]

def add_manual_message(client_id: str, source: str, sender: str, content: str) -> bool:
    """Add a manual message to a client"""
    conn = get_connection()
    c = conn.cursor()
    try:
        message_id = f"manual_{datetime.now().timestamp()}"
        c.execute('''
            INSERT INTO messages (message_id, client_id, source, timestamp, sender, content_text, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (message_id, client_id, source, datetime.now().isoformat(), sender, content, json.dumps({"manual": True})))

        # Update client's last_contact
        c.execute('''
            UPDATE clients SET last_contact = ? WHERE id = ?
        ''', (datetime.now().isoformat(), client_id))

        conn.commit()
        return True
    except Exception as e:
        print(f"Error adding manual message: {e}")
        return False
    finally:
        conn.close()

# ============ Client Functions ============

def get_all_clients() -> List[Dict[str, Any]]:
    """Get all clients with their pulse data"""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, owner, tier, risk, sentiment_score, last_contact, open_actions, archived, keywords FROM clients ORDER BY name")
    rows = c.fetchall()
    conn.close()

    clients = []
    for row in rows:
        client_id = row[0]
        pulse = get_latest_pulse(client_id)
        messages = get_messages_for_client(client_id)

        # Use stored last_contact, or fallback to latest message timestamp
        last_contact = row[6]
        if not last_contact and messages:
            # Get latest message timestamp
            last_contact = messages[0].get("timestamp", "") if messages else ""

        clients.append({
            "id": client_id,
            "name": row[1],
            "owner": row[2] or "",
            "tier": row[3] or "Growth",
            "risk": row[4] or "low",
            "sentimentScore": row[5] or 0.5,
            "lastContact": last_contact or "",
            "openActions": row[7] or 0,
            "archived": bool(row[8]) if row[8] is not None else False,
            "keywords": json.loads(row[9]) if row[9] else [],
            "pulse": pulse.model_dump() if pulse else None,
            "messages": messages
        })
    return clients

def get_client_by_id(client_id: str) -> Optional[Dict[str, Any]]:
    """Get a single client by ID"""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, owner, tier, risk, sentiment_score, last_contact, open_actions, archived, keywords FROM clients WHERE id = ?", (client_id,))
    row = c.fetchone()
    conn.close()

    if not row:
        return None

    pulse = get_latest_pulse(client_id)
    messages = get_messages_for_client(client_id)

    # Use stored last_contact, or fallback to latest message timestamp
    last_contact = row[6]
    if not last_contact and messages:
        last_contact = messages[0].get("timestamp", "") if messages else ""

    return {
        "id": row[0],
        "name": row[1],
        "owner": row[2] or "",
        "tier": row[3] or "Growth",
        "risk": row[4] or "low",
        "sentimentScore": row[5] or 0.5,
        "lastContact": last_contact or "",
        "openActions": row[7] or 0,
        "archived": bool(row[8]) if row[8] is not None else False,
        "keywords": json.loads(row[9]) if row[9] else [],
        "pulse": pulse.model_dump() if pulse else None,
        "messages": messages
    }

def create_client(name: str, owner: str, tier: str = "Growth", keywords: List[str] = None) -> Optional[str]:
    """Create a new client"""
    conn = get_connection()
    c = conn.cursor()
    try:
        client_id = f"c{datetime.now().timestamp()}"
        c.execute('''
            INSERT INTO clients (id, name, owner, tier, keywords, last_contact, archived)
            VALUES (?, ?, ?, ?, ?, ?, 0)
        ''', (client_id, name, owner, tier, json.dumps(keywords or []), datetime.now().isoformat()))
        conn.commit()
        return client_id
    except Exception as e:
        print(f"Error creating client: {e}")
        return None
    finally:
        conn.close()

def update_client(client_id: str, **kwargs) -> bool:
    """Update client fields"""
    allowed_fields = {"name", "owner", "tier", "risk", "sentiment_score", "open_actions", "archived", "keywords", "last_contact"}
    kwargs = {k: v for k, v in kwargs.items() if k in allowed_fields}

    if not kwargs:
        return False

    if "keywords" in kwargs:
        kwargs["keywords"] = json.dumps(kwargs["keywords"])

    conn = get_connection()
    c = conn.cursor()
    try:
        set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        c.execute(f"UPDATE clients SET {set_clause} WHERE id = ?", list(kwargs.values()) + [client_id])
        conn.commit()
        return c.rowcount > 0
    finally:
        conn.close()

def archive_client(client_id: str) -> bool:
    """Toggle client archive status"""
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("SELECT archived FROM clients WHERE id = ?", (client_id,))
        row = c.fetchone()
        if not row:
            return False
        new_archived = 0 if row[0] else 1
        c.execute("UPDATE clients SET archived = ? WHERE id = ?", (new_archived, client_id))
        conn.commit()
        return True
    finally:
        conn.close()

def delete_client(client_id: str) -> bool:
    """Delete a client"""
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("DELETE FROM clients WHERE id = ?", (client_id,))
        c.execute("DELETE FROM messages WHERE client_id = ?", (client_id,))
        c.execute("DELETE FROM pulse WHERE client_id = ?", (client_id,))
        c.execute("DELETE FROM pulse_history WHERE client_id = ?", (client_id,))
        c.execute("DELETE FROM sentiment_trend WHERE client_id = ?", (client_id,))
        conn.commit()
        return True
    finally:
        conn.close()

# ============ Pulse Functions ============

def save_pulse(pulse: ClientPulse):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT OR REPLACE INTO pulse
            (client_id, updated_at, summary, risks, action_items, sentiment_score, internal_notes, source_stats)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            pulse.client_id,
            pulse.updated_at.isoformat(),
            pulse.summary,
            json.dumps(pulse.risks),
            json.dumps([_serialize_action_item(item) for item in pulse.action_items]),
            pulse.sentiment_score,
            pulse.internal_notes,
            json.dumps(pulse.source_stats)
        ))

        # History record
        c.execute('''
            INSERT INTO pulse_history (client_id, updated_at, pulse_json)
            VALUES (?, ?, ?)
        ''', (pulse.client_id, pulse.updated_at.isoformat(), pulse.model_dump_json()))

        # Save sentiment trend point
        c.execute('''
            INSERT INTO sentiment_trend (client_id, date, score)
            VALUES (?, ?, ?)
        ''', (pulse.client_id, datetime.now().date().isoformat(), pulse.sentiment_score))

        # Get latest message timestamp for last_contact
        c.execute('''
            SELECT MAX(timestamp) FROM messages WHERE client_id = ?
        ''', (pulse.client_id,))
        last_msg_row = c.fetchone()
        latest_msg_time = last_msg_row[0] if last_msg_row and last_msg_row[0] else datetime.now().isoformat()

        # Update client with pulse data
        c.execute('''
            UPDATE clients SET
                sentiment_score = ?,
                last_pulse_at = ?,
                risk = ?,
                open_actions = ?,
                last_contact = ?
            WHERE id = ?
        ''', (pulse.sentiment_score, datetime.now().isoformat(), _calculate_risk(pulse), _count_open_actions(pulse), latest_msg_time, pulse.client_id))

        conn.commit()
        print(f"✅ Pulse saved for {pulse.client_id}")
    finally:
        conn.close()

def _calculate_risk(pulse: ClientPulse) -> str:
    """Calculate risk level based on sentiment and risks"""
    if pulse.sentiment_score >= 0.7 and not pulse.risks:
        return "low"
    elif pulse.sentiment_score >= 0.4 or len(pulse.risks) <= 1:
        return "medium"
    else:
        return "high"

def _count_open_actions(pulse: ClientPulse) -> int:
    """Count open action items"""
    return sum(1 for item in pulse.action_items if item.status == "open")

def get_latest_pulse(client_id: str) -> Optional[ClientPulse]:
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        SELECT pulse_json FROM pulse_history
        WHERE client_id = ? ORDER BY updated_at DESC LIMIT 1
    ''', (client_id,))
    row = c.fetchone()
    conn.close()
    if row and row[0]:
        try:
            return ClientPulse.model_validate_json(row[0])
        except Exception as e:
            print(f"⚠️ Pulse parse error: {e}")
    return None

def update_action_item_status(client_id: str, action_id: str, new_status: str) -> bool:
    """Toggle or update action item status"""
    pulse = get_latest_pulse(client_id)
    if not pulse:
        return False

    for item in pulse.action_items:
        if item.id == action_id or (not item.id and f"a{pulse.action_items.index(item)}" == action_id):
            item.status = new_status
            break

    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT OR REPLACE INTO pulse
            (client_id, updated_at, summary, risks, action_items, sentiment_score, internal_notes, source_stats)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            pulse.client_id,
            datetime.now().isoformat(),
            pulse.summary,
            json.dumps(pulse.risks),
            json.dumps([_serialize_action_item(item) for item in pulse.action_items]),
            pulse.sentiment_score,
            pulse.internal_notes,
            json.dumps(pulse.source_stats)
        ))
        conn.commit()
        return True
    finally:
        conn.close()

def update_internal_notes(client_id: str, notes: str) -> bool:
    """Update internal notes for a client"""
    pulse = get_latest_pulse(client_id)
    if not pulse:
        # Create a new pulse if none exists
        pulse = ClientPulse(
            client_id=client_id,
            updated_at=datetime.now(),
            summary="No messages analyzed yet.",
            risks=[],
            action_items=[],
            sentiment_score=0.5,
            internal_notes=notes,
            source_stats={}
        )
    else:
        pulse.internal_notes = notes

    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT OR REPLACE INTO pulse
            (client_id, updated_at, summary, risks, action_items, sentiment_score, internal_notes, source_stats)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            pulse.client_id,
            pulse.updated_at.isoformat(),
            pulse.summary,
            json.dumps(pulse.risks),
            json.dumps([_serialize_action_item(item) for item in pulse.action_items]),
            pulse.sentiment_score,
            pulse.internal_notes,
            json.dumps(pulse.source_stats)
        ))
        conn.commit()
        return True
    finally:
        conn.close()

# ============ Trend Functions ============

def get_sentiment_trend(client_id: str, days: int = 30) -> List[Dict[str, float]]:
    """Get sentiment trend for a client"""
    conn = get_connection()
    c = conn.cursor()
    start_date = (datetime.now() - timedelta(days=days)).date().isoformat()
    c.execute('''
        SELECT date, score FROM sentiment_trend
        WHERE client_id = ? AND date >= ?
        ORDER BY date ASC
    ''', (client_id, start_date))
    rows = c.fetchall()
    conn.close()
    # Add time to date string so JavaScript parses it correctly in local timezone
    return [{"date": row[0] + "T12:00:00", "score": row[1]} for row in rows]

# ============ Pipeline Functions ============

def log_pipeline_run(status: str, messages_processed: int, clients_updated: list, error_message: str = None):
    """Log a pipeline run to the database."""
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute('''
            INSERT INTO run_logs (run_at, status, messages_processed, clients_updated, error_message)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            status,
            messages_processed,
            json.dumps(clients_updated),
            error_message
        ))
        conn.commit()
    finally:
        conn.close()

def get_recent_logs(limit: int = 10):
    """Get recent pipeline run logs."""
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        SELECT id, run_at, status, messages_processed, clients_updated, error_message
        FROM run_logs ORDER BY run_at DESC LIMIT ?
    ''', (limit,))
    rows = c.fetchall()
    conn.close()
    return rows
