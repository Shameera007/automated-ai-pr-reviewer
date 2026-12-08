
from app.schemas.review import (
    Finding,
    FindingCategory,
    Severity,
    ReviewRequest,
    ReviewResult
)


def test_create_finding():
    finding = Finding(
        category=FindingCategory.BUG,
        severity=Severity.HIGH,
        file_path="calculator.py",
        line_number=5,
        title="Division by zero",
        explanation="The denominator may be zero.",
        suggestion="Check the denominator before dividing."
    )

    assert finding.category == FindingCategory.BUG
    assert finding.severity == Severity.HIGH


def test_create_review_request():
    request = ReviewRequest(
        repository="my-project",
        pull_request_number=12,
        files=["calculator.py"]
    )

    assert request.repository == "my-project"
    assert request.pull_request_number == 12


def test_create_review_result():
    result = ReviewResult(
        repository="my-project",
        pull_request_number=12,
        findings=[],
        total_findings=0,
        summary="No issues found."
    )

    assert result.total_findings == 0
    assert len(result.findings) == 0
