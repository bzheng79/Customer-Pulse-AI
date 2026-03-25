from datetime import datetime
from models import CanonicalMessage
from typing import List

def load_sandbox_data() -> List[CanonicalMessage]:
    """Returm' threee clients (Slack + Gmail + Zoom)"""
    messages = []

    # AcmeCorp
    messages.extend([
        CanonicalMessage(
            message_id="s1", source="slack", client_id="AcmeCorp",
            timestamp=datetime(2026, 2, 1, 9, 30),
            sender="alice@acme.com", content_text="Hey team, the Q1 contract is delayed again because of legal review. Anyone have an update?",
            metadata={"channel": "acme-sales"}
        ),
        CanonicalMessage(
            message_id="g1", source="gmail", client_id="AcmeCorp",
            timestamp=datetime(2026, 2, 3, 14, 0),
            sender="legal@acme.com", content_text="Please review the attached NDA changes before we sign.",
            metadata={"subject": "NDA Revision - Urgent"}
        ),
        CanonicalMessage(
            message_id="z1", source="zoom", client_id="AcmeCorp",
            timestamp=datetime(2026, 2, 5, 11, 0),
            sender="Meeting Bot", content_text="Transcript: Client mentioned budget cut and wants to push delivery to March.",
            metadata={"meeting_id": "abc123"}
        ),
    ])

    # BetaInc
    messages.extend([
        CanonicalMessage(
            message_id="s2", source="slack", client_id="BetaInc",
            timestamp=datetime(2026, 2, 2, 10, 15),
            sender="bob@beta.com", content_text="Everything is going great! On track for next week demo.",
            metadata={"channel": "beta-partners"}
        ),
        CanonicalMessage(
            message_id="g2", source="gmail", client_id="BetaInc",
            timestamp=datetime(2026, 2, 4, 16, 30),
            sender="ceo@beta.com", content_text="Super happy with the progress 👍",
            metadata={"subject": "Great work!"}
        ),
    ])

    # GammaTech (Risk)
    messages.extend([
        CanonicalMessage(
            message_id="s3", source="slack", client_id="GammaTech",
            timestamp=datetime(2026, 2, 6, 8, 45),
            sender="gamma_pm", content_text="URGENT: Integration is blocked by API rate limit. We need help ASAP.",
            metadata={"channel": "gamma-onboarding"}
        ),
        CanonicalMessage(
            message_id="z2", source="zoom", client_id="GammaTech",
            timestamp=datetime(2026, 2, 7, 13, 0),
            sender="Meeting Bot", content_text="Client sounded disappointed about the delay.",
            metadata={"meeting_id": "def456"}
        ),
    ])

    return messages