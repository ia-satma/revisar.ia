"""Tests for API handlers."""
import pytest
from backend.api import ReviewAPI
from backend.analyzer import CodeAnalyzer


class TestReviewAPI:
    """Tests for ReviewAPI class."""

    @pytest.fixture
    def api(self):
        """Create API instance for tests."""
        return ReviewAPI()

    @pytest.fixture
    def api_with_review(self, api):
        """Create API with an existing review."""
        api.submit_review({
            "code": "x = 1",
            "language": "python"
        })
        return api

    def test_init_default_analyzer(self):
        """Test API initializes with default analyzer."""
        api = ReviewAPI()
        assert isinstance(api.analyzer, CodeAnalyzer)

    def test_init_custom_analyzer(self):
        """Test API with custom analyzer."""
        analyzer = CodeAnalyzer(config={"custom": True})
        api = ReviewAPI(analyzer=analyzer)
        assert api.analyzer == analyzer

    # --- submit_review tests ---

    def test_submit_review_success(self, api):
        """Test successful review submission."""
        result = api.submit_review({
            "code": "def foo(): pass",
            "language": "python"
        })

        assert "request_id" in result
        assert result["status"] == "completed"
        assert "score" in result
        assert "findings_count" in result
        assert "summary" in result

    def test_submit_review_no_data(self, api):
        """Test submission with no data."""
        result = api.submit_review(None)
        assert result["error"] == "No data provided"
        assert result["status"] == 400

    def test_submit_review_empty_data(self, api):
        """Test submission with empty data."""
        result = api.submit_review({})
        assert result["error"] == "Code is required"
        assert result["status"] == 400

    def test_submit_review_missing_code(self, api):
        """Test submission without code."""
        result = api.submit_review({"language": "python"})
        assert result["error"] == "Code is required"
        assert result["status"] == 400

    def test_submit_review_missing_language(self, api):
        """Test submission without language."""
        result = api.submit_review({"code": "x = 1"})
        assert result["error"] == "Language is required"
        assert result["status"] == 400

    def test_submit_review_with_filename(self, api):
        """Test submission with optional filename."""
        result = api.submit_review({
            "code": "x = 1",
            "language": "python",
            "filename": "test.py"
        })
        assert "request_id" in result

    def test_submit_review_with_context(self, api):
        """Test submission with optional context."""
        result = api.submit_review({
            "code": "x = 1",
            "language": "python",
            "context": "Unit test helper"
        })
        assert "request_id" in result

    def test_submit_review_stores_result(self, api):
        """Test that submitted review is stored."""
        result = api.submit_review({
            "code": "x = 1",
            "language": "python"
        })

        request_id = result["request_id"]
        stored = api.get_review(request_id)
        assert "error" not in stored
        assert stored["request_id"] == request_id

    # --- get_review tests ---

    def test_get_review_success(self, api):
        """Test getting existing review."""
        submit_result = api.submit_review({
            "code": "print('test')",
            "language": "python"
        })
        request_id = submit_result["request_id"]

        result = api.get_review(request_id)

        assert result["request_id"] == request_id
        assert "status" in result
        assert "score" in result
        assert "findings" in result
        assert "summary" in result
        assert "created_at" in result

    def test_get_review_not_found(self, api):
        """Test getting non-existent review."""
        result = api.get_review("non-existent-id")
        assert result["error"] == "Review not found"
        assert result["status"] == 404

    def test_get_review_empty_id(self, api):
        """Test getting review with empty ID."""
        result = api.get_review("")
        assert result["error"] == "Request ID is required"
        assert result["status"] == 400

    def test_get_review_none_id(self, api):
        """Test getting review with None ID."""
        result = api.get_review(None)
        assert result["error"] == "Request ID is required"
        assert result["status"] == 400

    # --- get_review_findings tests ---

    def test_get_findings_all(self, api):
        """Test getting all findings."""
        submit_result = api.submit_review({
            "code": "print('debug')\npassword = 'secret'",
            "language": "python"
        })
        request_id = submit_result["request_id"]

        result = api.get_review_findings(request_id)

        assert result["request_id"] == request_id
        assert "count" in result
        assert "findings" in result
        assert result["count"] == len(result["findings"])

    def test_get_findings_filtered_by_severity(self, api):
        """Test getting findings filtered by severity."""
        submit_result = api.submit_review({
            "code": "print('debug')\npassword = 'secret'",
            "language": "python"
        })
        request_id = submit_result["request_id"]

        result = api.get_review_findings(request_id, severity="warning")

        for finding in result["findings"]:
            assert finding["severity"] == "warning"

    def test_get_findings_not_found(self, api):
        """Test getting findings for non-existent review."""
        result = api.get_review_findings("non-existent")
        assert result["error"] == "Review not found"
        assert result["status"] == 404

    def test_get_findings_no_matches(self, api):
        """Test getting findings with no severity matches."""
        submit_result = api.submit_review({
            "code": "x = 1",  # Clean code
            "language": "python"
        })
        request_id = submit_result["request_id"]

        result = api.get_review_findings(request_id, severity="critical")
        assert result["count"] == 0
        assert result["findings"] == []

    # --- list_reviews tests ---

    def test_list_reviews_empty(self, api):
        """Test listing reviews when none exist."""
        result = api.list_reviews()

        assert result["total"] == 0
        assert result["limit"] == 10
        assert result["offset"] == 0
        assert result["reviews"] == []

    def test_list_reviews_with_data(self, api):
        """Test listing reviews with existing data."""
        # Create some reviews
        for i in range(3):
            api.submit_review({
                "code": f"x = {i}",
                "language": "python"
            })

        result = api.list_reviews()

        assert result["total"] == 3
        assert len(result["reviews"]) == 3

    def test_list_reviews_pagination(self, api):
        """Test pagination of review list."""
        # Create 5 reviews
        for i in range(5):
            api.submit_review({
                "code": f"x = {i}",
                "language": "python"
            })

        result = api.list_reviews(limit=2, offset=1)

        assert result["total"] == 5
        assert result["limit"] == 2
        assert result["offset"] == 1
        assert len(result["reviews"]) == 2

    def test_list_reviews_sorted_by_date(self, api):
        """Test reviews are sorted by creation date (newest first)."""
        # Create reviews
        for i in range(3):
            api.submit_review({
                "code": f"x = {i}",
                "language": "python"
            })

        result = api.list_reviews()
        reviews = result["reviews"]

        # Verify descending order by created_at
        for i in range(len(reviews) - 1):
            assert reviews[i]["created_at"] >= reviews[i + 1]["created_at"]

    def test_list_reviews_contains_expected_fields(self, api):
        """Test listed reviews contain expected fields."""
        api.submit_review({
            "code": "x = 1",
            "language": "python"
        })

        result = api.list_reviews()
        review = result["reviews"][0]

        assert "request_id" in review
        assert "status" in review
        assert "score" in review
        assert "findings_count" in review
        assert "created_at" in review

    # --- delete_review tests ---

    def test_delete_review_success(self, api):
        """Test successful deletion."""
        submit_result = api.submit_review({
            "code": "x = 1",
            "language": "python"
        })
        request_id = submit_result["request_id"]

        result = api.delete_review(request_id)

        assert result["message"] == "Review deleted"
        assert result["status"] == 200

    def test_delete_review_removes_from_storage(self, api):
        """Test deletion removes from storage."""
        submit_result = api.submit_review({
            "code": "x = 1",
            "language": "python"
        })
        request_id = submit_result["request_id"]

        api.delete_review(request_id)

        get_result = api.get_review(request_id)
        assert get_result["error"] == "Review not found"

    def test_delete_review_not_found(self, api):
        """Test deleting non-existent review."""
        result = api.delete_review("non-existent")
        assert result["error"] == "Review not found"
        assert result["status"] == 404


class TestAPIIntegration:
    """Integration tests for API workflows."""

    @pytest.fixture
    def api(self):
        return ReviewAPI()

    def test_full_review_workflow(self, api):
        """Test complete review workflow."""
        # 1. Submit code for review
        submit_result = api.submit_review({
            "code": '''
def process_user(password="admin123"):
    print(f"Processing with {password}")
    # TODO: add validation
    try:
        save_to_db()
    except:
        pass
''',
            "language": "python",
            "filename": "user_handler.py"
        })

        assert submit_result["status"] == "completed"
        request_id = submit_result["request_id"]

        # 2. Get full review details
        review = api.get_review(request_id)
        assert len(review["findings"]) > 0
        assert review["score"] < 100

        # 3. Filter critical findings
        critical = api.get_review_findings(request_id, severity="critical")
        assert critical["count"] > 0

        # 4. List all reviews
        reviews = api.list_reviews()
        assert reviews["total"] == 1

        # 5. Delete review
        delete_result = api.delete_review(request_id)
        assert delete_result["status"] == 200

        # 6. Verify deletion
        reviews_after = api.list_reviews()
        assert reviews_after["total"] == 0

    def test_multiple_reviews_isolation(self, api):
        """Test that multiple reviews are isolated."""
        # Submit two different reviews
        result1 = api.submit_review({
            "code": "password = 'secret'",
            "language": "python"
        })
        result2 = api.submit_review({
            "code": "x = 1",
            "language": "python"
        })

        # Get each review
        review1 = api.get_review(result1["request_id"])
        review2 = api.get_review(result2["request_id"])

        # They should have different findings
        assert len(review1["findings"]) > 0
        assert len(review2["findings"]) == 0

        # Deleting one shouldn't affect the other
        api.delete_review(result1["request_id"])
        review2_after = api.get_review(result2["request_id"])
        assert "error" not in review2_after
