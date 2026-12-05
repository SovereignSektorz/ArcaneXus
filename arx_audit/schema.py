from dataclasses import dataclass
from typing import Literal

Status = Literal["pass", "fail", "unknown", "error"]
VALID = {"pass", "fail", "unknown", "error"}

@dataclass(frozen=True)
class Observation:
    check_id: str
    status: Status
    value: str
    evidence: str
    source: str
    unit: str | None = None

    def __post_init__(self):
        for name in ("check_id", "status", "value", "evidence", "source"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.status not in VALID:
            raise ValueError(f"invalid status: {self.status}")

    def payload(self):
        return {"check_id": self.check_id, "status": self.status,
                "value": self.value, "unit": self.unit,
                "evidence": self.evidence, "source": self.source}
