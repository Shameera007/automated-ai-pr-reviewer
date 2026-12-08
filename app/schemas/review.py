
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class FindingCategory(str, Enum):
    BUG = "BUG"
    SECURITY = "SECURITY"
    PERFORMANCE = "PERFORMANCE"
    ERROR_HANDLING = "ERROR_HANDLING"
    MAINTAINABILITY = "MAINTAINABILITY"


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Finding(BaseModel):
    category: FindingCategory
    severity: Severity
    file_path: str
    line_number: int
    title: str
    explanation: str
    suggestion: Optional[str] = None


class ChangedFile(BaseModel):
    filename: str
    status: str
    patch: Optional[str] = None
    additions: int = Field(default=0, ge=0)
    deletions: int = Field(default=0, ge=0)


class ReviewRequest(BaseModel):
    repository: str
    pull_request_number: int
    files: List[ChangedFile]


class ReviewResult(BaseModel):
    repository: str
    pull_request_number: int
    findings: List[Finding]
    total_findings: int
    summary: str
