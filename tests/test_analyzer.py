"""Tests for code analyzer."""
import pytest
from backend.analyzer import CodeAnalyzer, AIReviewEnhancer
from backend.models import (
    ReviewRequest, ReviewResult, ReviewStatus, Severity
)


class TestCodeAnalyzer:
    """Tests for CodeAnalyzer class."""

    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance for tests."""
        return CodeAnalyzer()

    def test_init_default_config(self, analyzer):
        """Test analyzer initializes with default config."""
        assert analyzer.config == {}
        assert len(analyzer.rules) > 0

    def test_init_custom_config(self):
        """Test analyzer with custom config."""
        config = {"max_line_length": 100}
        analyzer = CodeAnalyzer(config=config)
        assert analyzer.config == config

    def test_rules_loaded(self, analyzer):
        """Test that default rules are loaded."""
        expected_rules = [
            "hardcoded_secret",
            "todo_comment",
            "print_statement",
            "empty_except",
            "sql_injection",
            "long_line"
        ]
        for rule in expected_rules:
            assert rule in analyzer.rules

    def test_analyze_valid_request(self, analyzer):
        """Test analysis of valid code request."""
        request = ReviewRequest(
            code="x = 1\ny = 2",
            language="python"
        )
        result = analyzer.analyze(request)

        assert isinstance(result, ReviewResult)
        assert result.status == ReviewStatus.COMPLETED
        assert result.request_id is not None

    def test_analyze_invalid_request(self, analyzer):
        """Test analysis of invalid request."""
        request = ReviewRequest(code="", language="python")
        result = analyzer.analyze(request)

        assert result.status == ReviewStatus.FAILED

    def test_detect_hardcoded_secret(self, analyzer):
        """Test detection of hardcoded secrets."""
        code = '''
password = "super_secret_123"
api_key = 'my-api-key-here'
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        secret_findings = [
            f for f in result.findings if f.rule_id == "hardcoded_secret"
        ]
        assert len(secret_findings) >= 2
        assert all(f.severity == Severity.CRITICAL for f in secret_findings)

    def test_detect_todo_comment(self, analyzer):
        """Test detection of TODO comments."""
        code = '''
# TODO: Fix this later
def foo():
    // TODO implement
    pass
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        todo_findings = [
            f for f in result.findings if f.rule_id == "todo_comment"
        ]
        assert len(todo_findings) >= 1

    def test_detect_print_statement_python(self, analyzer):
        """Test detection of print statements in Python."""
        code = '''
def debug():
    print("debugging")
    print('more debug')
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        print_findings = [
            f for f in result.findings if f.rule_id == "print_statement"
        ]
        assert len(print_findings) >= 2
        assert all(f.severity == Severity.WARNING for f in print_findings)

    def test_print_statement_not_in_javascript(self, analyzer):
        """Test print statement rule not applied to JavaScript."""
        code = '''
function debug() {
    print("test")
}
'''
        request = ReviewRequest(code=code, language="javascript")
        result = analyzer.analyze(request)

        print_findings = [
            f for f in result.findings if f.rule_id == "print_statement"
        ]
        assert len(print_findings) == 0

    def test_detect_empty_except(self, analyzer):
        """Test detection of empty except blocks."""
        code = '''
try:
    risky_operation()
except:
    pass
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        except_findings = [
            f for f in result.findings if f.rule_id == "empty_except"
        ]
        assert len(except_findings) >= 1
        assert all(f.severity == Severity.ERROR for f in except_findings)

    def test_detect_sql_injection(self, analyzer):
        """Test detection of potential SQL injection."""
        code = '''
cursor.execute("SELECT * FROM users WHERE id = %s" % user_id)
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        sql_findings = [
            f for f in result.findings if f.rule_id == "sql_injection"
        ]
        assert len(sql_findings) >= 1
        assert all(f.severity == Severity.CRITICAL for f in sql_findings)

    def test_detect_long_line(self, analyzer):
        """Test detection of long lines."""
        long_line = "x = " + "a" * 120
        code = f'''
short_line = 1
{long_line}
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        long_findings = [
            f for f in result.findings if f.rule_id == "long_line"
        ]
        assert len(long_findings) >= 1

    def test_clean_code_no_findings(self, analyzer):
        """Test clean code produces no findings."""
        code = '''
def add(a, b):
    """Add two numbers."""
    return a + b
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        assert len(result.findings) == 0
        assert result.score == 100.0

    def test_summary_generated(self, analyzer):
        """Test summary is generated."""
        code = 'print("test")'
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        assert result.summary is not None
        assert len(result.summary) > 0

    def test_summary_clean_code(self, analyzer):
        """Test summary for clean code."""
        code = "x = 1"
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        assert "No issues found" in result.summary

    def test_findings_have_suggestions(self, analyzer):
        """Test that findings include suggestions."""
        code = 'password = "secret123"'
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        critical_findings = [
            f for f in result.findings if f.severity == Severity.CRITICAL
        ]
        assert len(critical_findings) > 0
        assert critical_findings[0].suggestion is not None

    def test_multiline_code(self, analyzer):
        """Test analysis of multiline code."""
        code = '''
import os

def main():
    password = "test123"
    print("Starting...")
    # TODO: add error handling
    try:
        do_something()
    except:
        pass

    return True

if __name__ == "__main__":
    main()
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        # Should find: hardcoded password, print, TODO, empty except
        assert len(result.findings) >= 4

    def test_finding_line_numbers(self, analyzer):
        """Test that findings have correct line numbers."""
        code = '''line1
line2
print("debug")
line4
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)

        print_findings = [
            f for f in result.findings if f.rule_id == "print_statement"
        ]
        assert len(print_findings) == 1
        assert print_findings[0].line_number == 3

    def test_language_case_insensitive(self, analyzer):
        """Test language matching is case insensitive."""
        code = 'print("test")'

        for lang in ["python", "Python", "PYTHON", "PyThOn"]:
            request = ReviewRequest(code=code, language=lang)
            result = analyzer.analyze(request)
            print_findings = [
                f for f in result.findings if f.rule_id == "print_statement"
            ]
            assert len(print_findings) > 0, f"Failed for language: {lang}"


class TestAIReviewEnhancer:
    """Tests for AIReviewEnhancer class."""

    def test_init_without_client(self):
        """Test enhancer without API client."""
        enhancer = AIReviewEnhancer()
        assert enhancer.api_client is None

    def test_init_with_client(self):
        """Test enhancer with API client."""
        mock_client = object()
        enhancer = AIReviewEnhancer(api_client=mock_client)
        assert enhancer.api_client is mock_client

    @pytest.mark.asyncio
    async def test_enhance_without_client(self):
        """Test enhance returns unchanged result without client."""
        enhancer = AIReviewEnhancer()
        result = ReviewResult(
            request_id="test",
            status=ReviewStatus.COMPLETED
        )
        enhanced = await enhancer.enhance_findings(result, "code")
        assert enhanced == result


class TestAnalyzerEdgeCases:
    """Edge case tests for analyzer."""

    @pytest.fixture
    def analyzer(self):
        return CodeAnalyzer()

    def test_empty_lines(self, analyzer):
        """Test handling of empty lines in code."""
        code = "\n\n\n"
        request = ReviewRequest(code=code, language="python")
        # Should not raise an error
        result = analyzer.analyze(request)
        assert result.status == ReviewStatus.COMPLETED

    def test_unicode_code(self, analyzer):
        """Test handling of unicode in code."""
        code = '''
# Comment with emoji 🎉
message = "Hello, 世界!"
print(message)
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)
        assert result.status == ReviewStatus.COMPLETED

    def test_very_long_code(self, analyzer):
        """Test handling of very long code."""
        code = "x = 1\n" * 10000
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)
        assert result.status == ReviewStatus.COMPLETED

    def test_special_characters(self, analyzer):
        """Test code with special characters."""
        code = '''
regex = r"\\d+\\.\\d+"
path = "C:\\Users\\test"
'''
        request = ReviewRequest(code=code, language="python")
        result = analyzer.analyze(request)
        assert result.status == ReviewStatus.COMPLETED

    def test_unknown_language(self, analyzer):
        """Test with unknown language."""
        code = "some code"
        request = ReviewRequest(code=code, language="brainfuck")
        result = analyzer.analyze(request)
        # Should still analyze with language-agnostic rules
        assert result.status == ReviewStatus.COMPLETED
