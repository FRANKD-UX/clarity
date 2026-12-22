from typing import Protocol

from ..services.extraction import NoteContext


class Provider(Protocol):
    configured: bool
    label: str
    model: str

    def analyze(self, context: NoteContext) -> str: ...
