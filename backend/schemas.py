from pydantic import BaseModel, field_validator
import re

AADHAAR_RE = re.compile(r"^\d{12}$")
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$", re.I)

class SubmissionIn(BaseModel):
    aadhaar: str
    name: str
    otp: str | None = None
    pan: str

    @field_validator("aadhaar")
    @classmethod
    def valid_aadhaar(cls, v: str) -> str:
        if not AADHAAR_RE.fullmatch(v or ""):
            raise ValueError("Aadhaar must be exactly 12 digits.")
        return v

    @field_validator("name")
    @classmethod
    def valid_name(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Name is required.")
        return v.strip()

    @field_validator("pan")
    @classmethod
    def valid_pan(cls, v: str) -> str:
        if not PAN_RE.fullmatch(v or ""):
            raise ValueError("PAN must match AAAAA9999A format.")
        return v.upper()

class SubmissionOut(SubmissionIn):
    id: int
