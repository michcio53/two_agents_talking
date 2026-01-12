import dataclasses
from typing import Any

@dataclasses.dataclass(frozen=True, slots=True)
class Message:
    id: str
    role: str # can be "user", "assistant", "system", "tool"
    sender: str
    recipient: str
    content: str
    meta: dict[str, Any] = dataclasses.field(default_factory=dict)
