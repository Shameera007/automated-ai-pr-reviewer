
from types import SimpleNamespace

import pytest

from app.schemas.review import (
    ChangedFile,
    Finding,
    FindingCategory,
    ReviewRequest,
    ReviewResult,
    Severity,
)

from app.services.ai_service import (
    AIReviewError,
    review_code,
    _get_added_line_numbers,
)


def create_request(
    filename="calculator.py",
    patch="@@ -1,1 +1,2 @@\n existing = 1\n+result = a / b"
):
    changed_file = ChangedFile(
        filename=filename,
        status="modified",
        patch=patch,
        additions=1,
        deletions=0,
    )

    return ReviewRequest(
        repository="my-project",
        pull_request_number=12,
        files=[changed_file],
    )


class FakeCompletions:

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def parse(self, **kwargs):

        if self.error:
            raise self.error

        assert kwargs["response_format"] == ReviewResult

        message = SimpleNamespace(
            parsed=self.result,
            refusal=None,
        )

        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=message)
            ]
        )


def test_review_code_returns_structured_result(monkeypatch):

    request = create_request()

    finding = Finding(
        category=FindingCategory.BUG,
        severity=Severity.HIGH,
        file_path="calculator.py",
        line_number=2,
        title="Possible division by zero",
        explanation="The denominator may be zero.",
        suggestion="Check the denominator before dividing.",
    )

    fake_result = ReviewResult(
        repository="my-project",
        pull_request_number=12,
        findings=[finding],
        total_findings=1,
        summary="One issue found.",
    )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=FakeCompletions(fake_result)
        )
    )

    monkeypatch.setattr(
        "app.services.ai_service._get_client",
        lambda: fake_client,
    )

    result = review_code(request)

    assert isinstance(result, ReviewResult)
    assert result.repository == "my-project"
    assert result.total_findings == 1
    assert result.findings[0].category == FindingCategory.BUG


def test_review_code_handles_no_reviewable_files():

    request = create_request(
        filename="logo.png",
        patch="some binary data",
    )

    result = review_code(request)

    assert result.findings == []
    assert result.total_findings == 0
    assert "No reviewable files" in result.summary


def test_review_code_rejects_findings_for_unknown_files(monkeypatch):

    request = create_request()

    invalid_finding = Finding(
        category=FindingCategory.BUG,
        severity=Severity.HIGH,
        file_path="secret.py",
        line_number=2,
        title="Unknown file issue",
        explanation="This file was not part of the submitted PR.",
        suggestion="Check the file.",
    )

    fake_result = ReviewResult(
        repository="my-project",
        pull_request_number=12,
        findings=[invalid_finding],
        total_findings=1,
        summary="One issue found.",
    )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=FakeCompletions(fake_result)
        )
    )

    monkeypatch.setattr(
        "app.services.ai_service._get_client",
        lambda: fake_client,
    )

    result = review_code(request)

    assert result.findings == []
    assert result.total_findings == 0


def test_review_code_rejects_unchanged_line(monkeypatch):

    request = create_request()

    finding = Finding(
        category=FindingCategory.BUG,
        severity=Severity.HIGH,
        file_path="calculator.py",
        line_number=1,
        title="Issue on unchanged line",
        explanation="This line was not added in the diff.",
        suggestion="Review the change.",
    )

    fake_result = ReviewResult(
        repository="my-project",
        pull_request_number=12,
        findings=[finding],
        total_findings=1,
        summary="One issue found.",
    )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=FakeCompletions(fake_result)
        )
    )

    monkeypatch.setattr(
        "app.services.ai_service._get_client",
        lambda: fake_client,
    )

    result = review_code(request)

    assert result.findings == []
    assert result.total_findings == 0


def test_get_added_line_numbers():

    patch = (
        "@@ -1,3 +1,4 @@\n"
        " existing line\n"
        "-old line\n"
        "+new line\n"
        " another existing line\n"
        "+another new line"
    )

    result = _get_added_line_numbers(patch)

    assert result == {2, 4}


def test_review_code_raises_error_when_api_fails(monkeypatch):

    request = create_request()

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=FakeCompletions(
                error=RuntimeError("API connection failed")
            )
        )
    )

    monkeypatch.setattr(
        "app.services.ai_service._get_client",
        lambda: fake_client,
    )

    with pytest.raises(AIReviewError):
        review_code(request)


def test_review_code_raises_error_when_response_is_missing(monkeypatch):

    request = create_request()

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=FakeCompletions(result=None)
        )
    )

    monkeypatch.setattr(
        "app.services.ai_service._get_client",
        lambda: fake_client,
    )

    with pytest.raises(AIReviewError):
        review_code(request)
