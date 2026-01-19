"""API handlers for revisar.ia."""
from typing import Dict, Any, Optional
from .analyzer import CodeAnalyzer
from .models import ReviewRequest, ReviewResult, ReviewStatus


class ReviewAPI:
    """API for code review operations."""

    def __init__(self, analyzer: Optional[CodeAnalyzer] = None):
        self.analyzer = analyzer or CodeAnalyzer()
        self._reviews: Dict[str, ReviewResult] = {}

    def submit_review(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Submit code for review."""
        if not data:
            return {"error": "No data provided", "status": 400}

        code = data.get("code")
        language = data.get("language")

        if not code:
            return {"error": "Code is required", "status": 400}
        if not language:
            return {"error": "Language is required", "status": 400}

        request = ReviewRequest(
            code=code,
            language=language,
            filename=data.get("filename"),
            context=data.get("context")
        )

        result = self.analyzer.analyze(request)
        self._reviews[result.request_id] = result

        return {
            "request_id": result.request_id,
            "status": result.status.value,
            "score": result.score,
            "findings_count": len(result.findings),
            "summary": result.summary
        }

    def get_review(self, request_id: str) -> Dict[str, Any]:
        """Get review results by ID."""
        if not request_id:
            return {"error": "Request ID is required", "status": 400}

        result = self._reviews.get(request_id)
        if not result:
            return {"error": "Review not found", "status": 404}

        return {
            "request_id": result.request_id,
            "status": result.status.value,
            "score": result.score,
            "findings": [f.to_dict() for f in result.findings],
            "summary": result.summary,
            "created_at": result.created_at.isoformat()
        }

    def get_review_findings(self, request_id: str, severity: Optional[str] = None) -> Dict[str, Any]:
        """Get findings for a review, optionally filtered by severity."""
        result = self._reviews.get(request_id)
        if not result:
            return {"error": "Review not found", "status": 404}

        findings = result.findings
        if severity:
            findings = [f for f in findings if f.severity.value == severity]

        return {
            "request_id": request_id,
            "count": len(findings),
            "findings": [f.to_dict() for f in findings]
        }

    def list_reviews(self, limit: int = 10, offset: int = 0) -> Dict[str, Any]:
        """List all reviews with pagination."""
        all_reviews = list(self._reviews.values())
        all_reviews.sort(key=lambda r: r.created_at, reverse=True)

        paginated = all_reviews[offset:offset + limit]

        return {
            "total": len(all_reviews),
            "limit": limit,
            "offset": offset,
            "reviews": [
                {
                    "request_id": r.request_id,
                    "status": r.status.value,
                    "score": r.score,
                    "findings_count": len(r.findings),
                    "created_at": r.created_at.isoformat()
                }
                for r in paginated
            ]
        }

    def delete_review(self, request_id: str) -> Dict[str, Any]:
        """Delete a review."""
        if request_id not in self._reviews:
            return {"error": "Review not found", "status": 404}

        del self._reviews[request_id]
        return {"message": "Review deleted", "status": 200}
