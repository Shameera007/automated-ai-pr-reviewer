
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from app.schemas.review import ReviewRequest, ReviewResult
from app.services.diff_processor import process_diff_files


# Load environment variables
load_dotenv()


class AIReviewError(Exception):
    """Raised when the AI code review cannot be completed."""


def _get_client():
    """Create the OpenAI client using the API key."""

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise AIReviewError(
            "OPENAI_API_KEY is missing. "
            "Add your API key to the project's .env file."
        )

    return OpenAI(api_key=api_key)


def _load_review_prompt():
    """Load the AI review instructions."""

    prompt_path = (
        Path(__file__).resolve().parents[1]
        / "prompts"
        / "code_review.txt"
    )

    try:
        return prompt_path.read_text(encoding="utf-8")

    except FileNotFoundError as error:
        raise AIReviewError(
            "The code review prompt file was not found."
        ) from error


def _build_user_message(request, processed_files):
    """Prepare changed-file information for the AI."""

    review_data = {
        "repository": request.repository,
        "pull_request_number": request.pull_request_number,
        "files": [
            {
                "filename": changed_file.filename,
                "status": changed_file.status,
                "additions": changed_file.additions,
                "deletions": changed_file.deletions,
                "patch": changed_file.patch,
            }
            for changed_file in processed_files
        ],
    }

    return json.dumps(
        review_data,
        indent=2,
        ensure_ascii=False
    )


def review_code(request: ReviewRequest) -> ReviewResult:
    """
    Review changed files using an AI model.

    Returns a validated ReviewResult.
    """

    # Step 1: Filter changed files
    processing_result = process_diff_files(request.files)

    processed_files = processing_result.processed_files

    # Step 2: Handle files that cannot be reviewed
    if not processed_files:
        skipped_count = len(processing_result.skipped_files)

        return ReviewResult(
            repository=request.repository,
            pull_request_number=request.pull_request_number,
            findings=[],
            total_findings=0,
            summary=(
                "No reviewable files were available after filtering. "
                f"{skipped_count} file(s) were skipped."
            ),
        )

    try:
        # Step 3: Load prompt
        system_prompt = _load_review_prompt()

        # Step 4: Prepare input
        user_message = _build_user_message(
            request,
            processed_files
        )

        # Step 5: Connect to OpenAI
        client = _get_client()

        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

        # Step 6: Request structured AI output
        completion = client.chat.completions.parse(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_message,
                },
            ],
            response_format=ReviewResult,
        )

        # Step 7: Extract AI response
        message = completion.choices[0].message

        if message.refusal:
            raise AIReviewError(
                "The AI model refused to review the submitted code."
            )

        ai_result = message.parsed

        if ai_result is None:
            raise AIReviewError(
                "The AI model did not return a valid structured review."
            )

        # Step 8: Validate findings
        allowed_files = {
            changed_file.filename
            for changed_file in processed_files
        }

        valid_findings = []
        seen_findings = set()

        for finding in ai_result.findings:

            if finding.file_path not in allowed_files:
                continue

            if finding.line_number < 1:
                continue

            finding_key = (
                finding.category,
                finding.severity,
                finding.file_path,
                finding.line_number,
                finding.title,
            )

            if finding_key in seen_findings:
                continue

            seen_findings.add(finding_key)
            valid_findings.append(finding)

        # Step 9: Build final result
        summary = ai_result.summary

        if len(valid_findings) < len(ai_result.findings):
            summary += (
                " Some findings were excluded because they "
                "were duplicated or referenced invalid files "
                "or line numbers."
            )

        return ReviewResult(
            repository=request.repository,
            pull_request_number=request.pull_request_number,
            findings=valid_findings,
            total_findings=len(valid_findings),
            summary=summary,
        )

    except AIReviewError:
        raise

    except Exception as error:
        raise AIReviewError(
            "The AI code review failed. Check your API key, "
            "model configuration, network connection, and API response."
        ) from error
