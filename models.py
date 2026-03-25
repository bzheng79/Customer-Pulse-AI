from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Literal, List, Optional, Dict
from enum import Enum

class ClientTier(str, Enum):
    ENTERPRISE = "Enterprise"
    GROWTH = "Growth"
    STARTUP = "Startup"

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class ActionStatus(str, Enum):
    OPEN = "open"
    DONE = "done"
    CANCELLED = "cancelled"

class MessageSource(str, Enum):
    SLACK = "slack"
    GMAIL = "gmail"
    ZOOM = "zoom"

class CanonicalMessage(BaseModel):
    message_id: str
    source: Literal["slack", "gmail", "zoom"]
    client_id: str
    timestamp: datetime
    sender: str
    content_text: str
    thread_id: Optional[str] = None
    metadata: Dict = Field(default_factory=dict)

class ActionItem(BaseModel):
    id: Optional[str] = None
    task: str
    owner: Optional[str] = None
    due_date: Optional[date] = None
    status: Literal["open", "done", "cancelled"] = "open"

class ClientPulse(BaseModel):
    client_id: str
    updated_at: datetime
    summary: str
    risks: List[str]
    action_items: List[ActionItem]
    sentiment_score: float = 0.0
    internal_notes: str = ""
    source_stats: Dict = Field(default_factory=dict)

# Design Doc v2 - Extended Client Model
class Client(BaseModel):
    id: str
    name: str
    owner: str
    tier: ClientTier = ClientTier.GROWTH
    risk: RiskLevel = RiskLevel.LOW
    sentiment_score: float = 0.5
    last_contact: Optional[datetime] = None
    open_actions: int = 0
    archived: bool = False
    keywords: List[str] = Field(default_factory=list)
    pulse: Optional[ClientPulse] = None
    messages: List[CanonicalMessage] = Field(default_factory=list)

class TrendPoint(BaseModel):
    date: str
    score: float
