
from app.schemas.review import (
    Finding,
    FindingCategory,
    Severity,
    ReviewRequest,
    ReviewResult,
    ChangedFile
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


def test_create_changed_file():
    changed_file = ChangedFile(
        filename="calculator.py",
        status="modified",
        patch="@@ -1,3 +1,4 @@\n+result = a / b",
        additions=1,
        deletions=0
    )

    assert changed_file.filename == "calculator.py"
    assert changed_file.status == "modified"


def test_create_review_request():
    changed_file = ChangedFile(
        filename="calculator.py",
        status="modified",
        patch="@@ -1,3 +1,4 @@\n+result = a / b",
        additions=1,
        deletions=0
    )

    request = ReviewRequest(
        repository="my-project",
        pull_request_number=12,
        files=[changed_file]
    )

    assert request.repository == "my-project"
    assert request.pull_request_number == 12
    assert request.files[0].filename == "calculator.py"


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
