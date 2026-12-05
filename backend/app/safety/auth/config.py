"""Login settings (MVP item 4). Defaults are the week 2 plan's answers (DECISIONS.md, 5 Dec 2026)."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AuthConfig:
    rp_id: str
    rp_name: str
    origin: str
    session_days: int = 30
    fresh_seconds: int = 120
    recovery_code_count: int = 10
    max_failures: int = 5
    failure_window_seconds: int = 15 * 60
    lockout_seconds: int = 15 * 60
    pc_token_seconds: int = 10 * 60
    challenge_seconds: int = 5 * 60

    @classmethod
    def from_env(cls) -> "AuthConfig":
        """Reads `WEBAUTHN_RP_ID` and `WEBAUTHN_ORIGIN` (names in `.env.example`)."""
        return cls(rp_id=os.environ["WEBAUTHN_RP_ID"], rp_name="ArgusWatch", origin=os.environ["WEBAUTHN_ORIGIN"])
