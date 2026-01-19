"""Tests for data models."""
import pytest
from datetime import datetime
from backend.models import (
    CodeFinding, ReviewRequest, ReviewResult,
    Severity, ReviewStatus
)


class TestSeverity:
    """Tests for Severity enum."""

    def test_severity_values(self):
        """Test all severity values exist."""
        assert Severity.INFO.value == "info"
        assert Severity.WARNING.value == "warning"
        assert Severity.ERROR.value == "error"
        assert Severity.CRITICAL.value == "critical"

    def test_severity_ordering(self):
        """Test severity can be compared for ordering logic."""
        severities = [Severity.CRITICAL, Severity.INFO, Severity.ERROR, Severity.WARNING]
        # Verify all unique
        assert len(set(severities)) == 4


class TestReviewStatus:
    """Tests for ReviewStatus enum."""

    def test_status_values(self):
        """Test all status values exist."""
        assert ReviewStatus.PENDING.value == "pending"
        assert ReviewStatus.IN_PROGRESS.value == "in_progress"
        assert ReviewStatus.COMPLETED.value == "completed"
        assert ReviewStatus.FAILED.value == "failed"


class TestCodeFinding:
    """Tests for CodeFinding dataclass."""

    def test_create_finding_minimal(self):
        """Test creating finding with minimal required fields."""
        finding = CodeFinding(
            line_number=10,
            message="Test message",
            severity=Severity.WARNING,
            rule_id="test_rule"
        )
        assert finding.line_number == 10
        assert finding.message == "Test message"
        assert finding.severity == Severity.WARNING
        assert finding.rule_id == "test_rule"
        assert finding.suggestion is None

    def test_create_finding_with_suggestion(self):
        """Test creating finding with suggestion."""
        finding = CodeFinding(
            line_number=5,
            message="Issue found",
            severity=Severity.ERROR,
            rule_id="error_rule",
            suggestion="Fix this way"
        )
        assert finding.suggestion == "Fix this way"

    def test_to_dict(self):
        """Test conversion to dictionary."""
        finding = CodeFinding(
            line_number=1,
            message="Test",
            severity=Severity.INFO,
            rule_id="rule1",
            suggestion="Suggestion"
        )
        result = finding.to_dict()

        assert result["line_number"] == 1
        assert result["message"] == "Test"
        assert result["severity"] == "info"
        assert result["rule_id"] == "rule1"
        assert result["suggestion"] == "Suggestion"

    def test_to_dict_without_suggestion(self):
        """Test to_dict handles None suggestion."""
        finding = CodeFinding(
            line_number=1,
            message="Test",
            severity=Severity.INFO,
            rule_id="rule1"
        )
        result = finding.to_dict()
        assert result["suggestion"] is None


class TestReviewRequest:
    """Tests for ReviewRequest dataclass."""

    def test_create_request_minimal(self):
        """Test creating request with minimal fields."""
        request = ReviewRequest(
            code="print('hello')",
            language="python"
        )
        assert request.code == "print('hello')"
        assert request.language == "python"
        assert request.filename is None
        assert request.context is None

    def test_create_request_full(self):
        """Test creating request with all fields."""
        request = ReviewRequest(
            code="const x = 1;",
            language="javascript",
            filename="app.js",
            context="React component"
        )
        assert request.filename == "app.js"
        assert request.context == "React component"

    def test_validate_valid_request(self):
        """Test validation of valid request."""
        request = ReviewRequest(code="x = 1", language="python")
        assert request.validate() is True

    def test_validate_empty_code(self):
        """Test validation fails with empty code."""
        request = ReviewRequest(code="", language="python")
        assert request.validate() is False

    def test_validate_whitespace_code(self):
        """Test validation fails with whitespace-only code."""
        request = ReviewRequest(code="   \n\t  ", language="python")
        assert request.validate() is False

    def test_validate_no_language(self):
        """Test validation fails without language."""
        request = ReviewRequest(code="x = 1", language="")
        assert request.validate() is False

    def test_validate_none_language(self):
        """Test validation fails with None language."""
        request = ReviewRequest(code="x = 1", language=None)
        assert request.validate() is False


class TestReviewResult:
    """Tests for ReviewResult dataclass."""

    def test_create_result_minimal(self):
        """Test creating result with minimal fields."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.PENDING
        )
        assert result.request_id == "test-123"
        assert result.status == ReviewStatus.PENDING
        assert result.findings == []
        assert result.summary is None
        assert result.score is None
        assert isinstance(result.created_at, datetime)
        assert result.completed_at is None

    def test_add_finding(self):
        """Test adding findings to result."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.IN_PROGRESS
        )
        finding = CodeFinding(
            line_number=1,
            message="Issue",
            severity=Severity.WARNING,
            rule_id="rule1"
        )
        result.add_finding(finding)

        assert len(result.findings) == 1
        assert result.findings[0] == finding

    def test_add_multiple_findings(self):
        """Test adding multiple findings."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.IN_PROGRESS
        )
        for i in range(5):
            result.add_finding(CodeFinding(
                line_number=i,
                message=f"Issue {i}",
                severity=Severity.INFO,
                rule_id=f"rule{i}"
            ))

        assert len(result.findings) == 5

    def test_get_findings_by_severity(self):
        """Test filtering findings by severity."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        result.add_finding(CodeFinding(1, "Info 1", Severity.INFO, "r1"))
        result.add_finding(CodeFinding(2, "Warning 1", Severity.WARNING, "r2"))
        result.add_finding(CodeFinding(3, "Info 2", Severity.INFO, "r3"))
        result.add_finding(CodeFinding(4, "Error 1", Severity.ERROR, "r4"))

        info_findings = result.get_findings_by_severity(Severity.INFO)
        warning_findings = result.get_findings_by_severity(Severity.WARNING)
        error_findings = result.get_findings_by_severity(Severity.ERROR)
        critical_findings = result.get_findings_by_severity(Severity.CRITICAL)

        assert len(info_findings) == 2
        assert len(warning_findings) == 1
        assert len(error_findings) == 1
        assert len(critical_findings) == 0

    def test_has_critical_findings_true(self):
        """Test detection of critical findings."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        result.add_finding(CodeFinding(1, "Info", Severity.INFO, "r1"))
        result.add_finding(CodeFinding(2, "Critical!", Severity.CRITICAL, "r2"))

        assert result.has_critical_findings() is True

    def test_has_critical_findings_false(self):
        """Test no critical findings."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        result.add_finding(CodeFinding(1, "Info", Severity.INFO, "r1"))
        result.add_finding(CodeFinding(2, "Warning", Severity.WARNING, "r2"))

        assert result.has_critical_findings() is False

    def test_has_critical_findings_empty(self):
        """Test no findings at all."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        assert result.has_critical_findings() is False

    def test_calculate_score_no_findings(self):
        """Test perfect score with no findings."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        score = result.calculate_score()
        assert score == 100.0
        assert result.score == 100.0

    def test_calculate_score_with_findings(self):
        """Test score calculation with various findings."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        # INFO: 1 point, WARNING: 5 points, ERROR: 15 points
        result.add_finding(CodeFinding(1, "Info", Severity.INFO, "r1"))
        result.add_finding(CodeFinding(2, "Warning", Severity.WARNING, "r2"))
        result.add_finding(CodeFinding(3, "Error", Severity.ERROR, "r3"))

        score = result.calculate_score()
        # 100 - 1 - 5 - 15 = 79
        assert score == 79.0

    def test_calculate_score_minimum_zero(self):
        """Test score never goes below zero."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        # Add many critical findings (30 points each)
        for i in range(10):
            result.add_finding(CodeFinding(
                i, "Critical", Severity.CRITICAL, f"r{i}"
            ))

        score = result.calculate_score()
        assert score == 0.0

    def test_calculate_score_updates_instance(self):
        """Test that calculate_score updates the instance score."""
        result = ReviewResult(
            request_id="test-123",
            status=ReviewStatus.COMPLETED
        )
        assert result.score is None
        result.calculate_score()
        assert result.score is not None
