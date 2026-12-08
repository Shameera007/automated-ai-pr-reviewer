
import pytest

from app.schemas.review import ChangedFile
from app.services.diff_processor import process_diff_files


def create_changed_file(
    filename="calculator.py",
    patch="@@ -1,2 +1,3 @@\n+result = a + b",
):
    return ChangedFile(
        filename=filename,
        status="modified",
        patch=patch,
        additions=1,
        deletions=0,
    )


def test_process_valid_file():
    file = create_changed_file()

    result = process_diff_files([file])

    assert len(result.processed_files) == 1
    assert len(result.skipped_files) == 0
    assert result.processed_files[0].filename == "calculator.py"


def test_skip_binary_file():
    file = create_changed_file(
        filename="images/logo.png"
    )

    result = process_diff_files([file])

    assert len(result.processed_files) == 0
    assert result.skipped_files[0].reason == "Binary file"


def test_skip_file_without_patch():
    file = create_changed_file(patch=None)

    result = process_diff_files([file])

    assert len(result.processed_files) == 0
    assert result.skipped_files[0].reason == (
        "No usable diff patch available"
    )


def test_skip_minified_file():
    file = create_changed_file(
        filename="static/app.min.js"
    )

    result = process_diff_files([file])

    assert len(result.processed_files) == 0
    assert result.skipped_files[0].reason == "Minified file"


def test_skip_generated_directory():
    file = create_changed_file(
        filename="node_modules/package/index.js"
    )

    result = process_diff_files([file])

    assert len(result.processed_files) == 0
    assert result.skipped_files[0].reason == (
        "Generated or dependency directory"
    )


def test_skip_oversized_file():
    file = create_changed_file(
        patch="A" * 100
    )

    result = process_diff_files(
        [file],
        max_file_chars=50,
    )

    assert len(result.processed_files) == 0
    assert result.skipped_files[0].reason == (
        "File diff exceeds the individual size limit"
    )


def test_respect_total_character_limit():
    first_file = create_changed_file(
        filename="first.py",
        patch="A" * 30,
    )

    second_file = create_changed_file(
        filename="second.py",
        patch="B" * 30,
    )

    result = process_diff_files(
        [first_file, second_file],
        max_total_chars=50,
    )

    assert len(result.processed_files) == 1
    assert result.processed_files[0].filename == "first.py"
    assert result.total_characters == 30
    assert len(result.skipped_files) == 1


def test_respect_maximum_file_count():
    files = [
        create_changed_file(filename="first.py"),
        create_changed_file(filename="second.py"),
    ]

    result = process_diff_files(
        files,
        max_files=1,
    )

    assert len(result.processed_files) == 1
    assert result.processed_files[0].filename == "first.py"
    assert len(result.skipped_files) == 1
    assert result.skipped_files[0].reason == (
        "Maximum number of files reached"
    )


def test_reject_invalid_limits():
    with pytest.raises(ValueError):
        process_diff_files([], max_files=0)

    with pytest.raises(ValueError):
        process_diff_files([], max_file_chars=0)

    with pytest.raises(ValueError):
        process_diff_files([], max_total_chars=0)
