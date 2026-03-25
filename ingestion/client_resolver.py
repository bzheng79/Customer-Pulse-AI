from typing import Dict, List, Optional

CLIENT_KEYWORDS: Dict[str, List[str]] = {
    "AcmeCorp": ["acme"],
    "BetaInc": ["beta"],
    "GammaTech": ["gamma"],
}

DOMAIN_MAP: Dict[str, str] = {
    "acme.com": "AcmeCorp",
    "beta.com": "BetaInc",
    "gamma.com": "GammaTech",
}

def resolve_client(raw: dict, source: str) -> Optional[str]:
    text = str(raw).lower()

    # 1. Slack: channel name
    if source == "slack":
        channel = raw.get("channel", "").lower()
        for client, keywords in CLIENT_KEYWORDS.items():
            if any(k in channel for k in keywords):
                return client

    # 2. Gmail: domain
    elif source == "gmail":
        for field in ["from", "to"]:
            addr = raw.get(field, "").lower()
            for domain, client in DOMAIN_MAP.items():
                if domain in addr:
                    return client

    # 3. Zoom: filename keyword (caller passes filename hint)
    elif source == "zoom":
        filename_hint = raw.get("filename_hint", "").lower()
        for client, keywords in CLIENT_KEYWORDS.items():
            if any(k in filename_hint for k in keywords):
                return client
        # fallback: content keyword
        for client, keywords in CLIENT_KEYWORDS.items():
            if any(k in text for k in keywords):
                return client

    #  fallback
    for client, keywords in CLIENT_KEYWORDS.items():
        if any(k in text for k in keywords):
            return client

    return None  # unknown → will be skipped