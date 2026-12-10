"""Conversation state (L3). Short-term, per-session, in-memory only."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class ConversationState:
    crop: str | None = None          # crop currently being discussed
    topic: str | None = None         # last topic (season/water/soil/pests/harvest)
    pending_query: str | None = None # question waiting for a clarification answer
    turn: int = 0
    history: list[dict] = field(default_factory=list)  # [{turn, user, bot, kind, sources}]

    def reset(self) -> None:
        self.crop = self.topic = self.pending_query = None
        self.turn = 0
        self.history.clear()
