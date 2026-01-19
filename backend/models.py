"""Data models for code review system."""
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum
from datetime import datetime


class Severity(Enum):
    """Severity levels for code review findings."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ReviewStatus(Enum):
    """Status of a code review."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class CodeFinding:
    """Represents a single finding from code analysis."""
    line_number: int
    message: str
    severity: Severity
    rule_id: str
    suggestion: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "line_number": self.line_number,
            "message": self.message,
            "severity": self.severity.value,
            "rule_id": self.rule_id,
            "suggestion": self.suggestion
        }


@dataclass
class ReviewRequest:
    """Request to review code."""
    code: str
    language: str
    filename: Optional[str] = None
    context: Optional[str] = None

    def validate(self) -> bool:
        """Validate the review request."""
        if not self.code or not self.code.strip():
            return False
        if not self.language:
            return False
        return True


@dataclass
class ReviewResult:
    """Result of a code review."""
    request_id: str
    status: ReviewStatus
    findings: List[CodeFinding] = field(default_factory=list)
    summary: Optional[str] = None
    score: Optional[float] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    def add_finding(self, finding: CodeFinding) -> None:
        """Add a finding to the review result."""
        self.findings.append(finding)

    def get_findings_by_severity(self, severity: Severity) -> List[CodeFinding]:
        """Get all findings of a specific severity."""
        return [f for f in self.findings if f.severity == severity]

    def has_critical_findings(self) -> bool:
        """Check if there are any critical findings."""
        return any(f.severity == Severity.CRITICAL for f in self.findings)

    def calculate_score(self) -> float:
        """Calculate review score based on findings."""
        if not self.findings:
            return 100.0

        severity_weights = {
            Severity.INFO: 1,
            Severity.WARNING: 5,
            Severity.ERROR: 15,
            Severity.CRITICAL: 30
        }

        total_deduction = sum(
            severity_weights[f.severity] for f in self.findings
        )

        score = max(0, 100 - total_deduction)
        self.score = score
        return score
