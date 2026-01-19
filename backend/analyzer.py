"""Code analysis engine for revisar.ia."""
import re
from typing import List, Dict, Any, Optional
from .models import CodeFinding, Severity, ReviewRequest, ReviewResult, ReviewStatus
import uuid


class CodeAnalyzer:
    """Analyzes code for common issues and best practices."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.rules = self._load_rules()

    def _load_rules(self) -> Dict[str, dict]:
        """Load analysis rules."""
        return {
            "hardcoded_secret": {
                "pattern": r'(?:password|secret|api_key|token)\s*=\s*["\'][^"\']+["\']',
                "severity": Severity.CRITICAL,
                "message": "Potential hardcoded secret detected"
            },
            "todo_comment": {
                "pattern": r'#\s*TODO|//\s*TODO|/\*\s*TODO',
                "severity": Severity.INFO,
                "message": "TODO comment found"
            },
            "print_statement": {
                "pattern": r'\bprint\s*\(',
                "severity": Severity.WARNING,
                "message": "Debug print statement found"
            },
            "empty_except": {
                "pattern": r'except\s*:\s*\n\s*pass',
                "severity": Severity.ERROR,
                "message": "Empty except block - errors are silently ignored"
            },
            "sql_injection": {
                "pattern": r'execute\s*\(\s*["\'].*%s.*["\']',
                "severity": Severity.CRITICAL,
                "message": "Potential SQL injection vulnerability"
            },
            "long_line": {
                "pattern": r'^.{120,}$',
                "severity": Severity.INFO,
                "message": "Line exceeds 120 characters"
            }
        }

    def analyze(self, request: ReviewRequest) -> ReviewResult:
        """Analyze code and return findings."""
        if not request.validate():
            result = ReviewResult(
                request_id=str(uuid.uuid4()),
                status=ReviewStatus.FAILED
            )
            return result

        result = ReviewResult(
            request_id=str(uuid.uuid4()),
            status=ReviewStatus.IN_PROGRESS
        )

        lines = request.code.split('\n')

        for rule_id, rule in self.rules.items():
            if not self._should_apply_rule(rule_id, request.language):
                continue

            findings = self._apply_rule(lines, rule_id, rule)
            for finding in findings:
                result.add_finding(finding)

        result.status = ReviewStatus.COMPLETED
        result.calculate_score()
        result.summary = self._generate_summary(result)

        return result

    def _should_apply_rule(self, rule_id: str, language: str) -> bool:
        """Check if a rule should be applied for the given language."""
        language_specific_rules = {
            "print_statement": ["python"],
            "empty_except": ["python"],
        }

        if rule_id in language_specific_rules:
            return language.lower() in language_specific_rules[rule_id]
        return True

    def _apply_rule(self, lines: List[str], rule_id: str, rule: dict) -> List[CodeFinding]:
        """Apply a single rule to the code."""
        findings = []
        pattern = re.compile(rule["pattern"], re.IGNORECASE | re.MULTILINE)

        for line_num, line in enumerate(lines, start=1):
            if pattern.search(line):
                findings.append(CodeFinding(
                    line_number=line_num,
                    message=rule["message"],
                    severity=rule["severity"],
                    rule_id=rule_id,
                    suggestion=self._get_suggestion(rule_id)
                ))

        return findings

    def _get_suggestion(self, rule_id: str) -> Optional[str]:
        """Get improvement suggestion for a rule."""
        suggestions = {
            "hardcoded_secret": "Use environment variables or a secrets manager",
            "todo_comment": "Consider creating a ticket to track this work",
            "print_statement": "Use proper logging instead of print statements",
            "empty_except": "Handle specific exceptions and log errors",
            "sql_injection": "Use parameterized queries",
            "long_line": "Break into multiple lines or extract variables"
        }
        return suggestions.get(rule_id)

    def _generate_summary(self, result: ReviewResult) -> str:
        """Generate a summary of the review."""
        total = len(result.findings)
        if total == 0:
            return "No issues found. Code looks good!"

        by_severity = {}
        for finding in result.findings:
            sev = finding.severity.value
            by_severity[sev] = by_severity.get(sev, 0) + 1

        parts = [f"Found {total} issue(s):"]
        for sev, count in sorted(by_severity.items()):
            parts.append(f"  - {sev}: {count}")

        return "\n".join(parts)


class AIReviewEnhancer:
    """Enhances code reviews with AI-generated suggestions."""

    def __init__(self, api_client=None):
        self.api_client = api_client

    async def enhance_findings(self, result: ReviewResult, code: str) -> ReviewResult:
        """Add AI-generated suggestions to findings."""
        if not self.api_client:
            return result

        for finding in result.findings:
            if finding.severity in [Severity.ERROR, Severity.CRITICAL]:
                suggestion = await self._get_ai_suggestion(
                    code, finding
                )
                if suggestion:
                    finding.suggestion = suggestion

        return result

    async def _get_ai_suggestion(self, code: str, finding: CodeFinding) -> Optional[str]:
        """Get AI-generated suggestion for a finding."""
        # This would call an AI API in production
        return None
