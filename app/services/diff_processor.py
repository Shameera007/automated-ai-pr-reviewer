
from dataclasses import dataclass
from typing import List

from app.schemas.review import ChangedFile


# Files and folders that should not be sent to the AI reviewer
IGNORED_DIRECTORIES = {
    "node_modules",
    "vendor",
    "dist",
    "build",
    "coverage",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    "target",
    "out",
    "generated",
}


# Common binary file extensions
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico",
    ".pdf", ".zip", ".tar", ".gz", ".7z",
    ".exe", ".dll", ".so", ".dylib",
    ".mp3", ".mp4", ".wav", ".avi",
    ".woff", ".woff2", ".ttf", ".otf",
    ".class", ".jar", ".pyc", ".bin",
}


# Generated or dependency lock files that usually do not need review
IGNORED_FILENAMES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "pipfile.lock",
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
}


@dataclass
class SkippedFile:
    filename: str
    reason: str


@dataclass
class DiffProcessingResult:
    processed_files: List[ChangedFile]
    skipped_files: List[SkippedFile]
    total_characters: int


def get_skip_reason(filename: str, patch: str | None) -> str | None:
    """
    Check whether a changed file should be skipped.

    Returns a reason when the file should be skipped.
    Returns None when the file can be processed.
    """

    normalized_path = filename.replace("\\", "/").lower()
    path_parts = normalized_path.split("/")
    file_name = path_parts[-1]

    # Skip generated and dependency directories
    if any(part in IGNORED_DIRECTORIES for part in path_parts):
        return "Generated or dependency directory"

    # Skip common dependency lock files
    if file_name in IGNORED_FILENAMES:
        return "Dependency lock file"

    # Skip minified files
    if file_name.endswith((".min.js", ".min.css")):
        return "Minified file"

    # Skip commonly generated source files
    if (
        file_name.endswith(".generated.cs")
        or file_name.endswith(".g.cs")
        or file_name.endswith(".pb.go")
        or file_name.endswith("_pb2.py")
    ):
        return "Generated source file"

    # Skip binary files
    for extension in BINARY_EXTENSIONS:
        if file_name.endswith(extension):
            return "Binary file"

    # GitHub may not provide a patch for binary or very large files
    if patch is None or not patch.strip():
        return "No usable diff patch available"

    return None


def process_diff_files(
    files: List[ChangedFile],
    max_files: int = 20,
    max_file_chars: int = 12000,
    max_total_chars: int = 50000,
) -> DiffProcessingResult:
    """
    Filter and prepare changed files before sending them to the AI reviewer.

    Oversized files are skipped rather than having their patches truncated.
    This preserves the original diff and its line information.
    """

    if max_files <= 0:
        raise ValueError("max_files must be greater than zero")

    if max_file_chars <= 0:
        raise ValueError("max_file_chars must be greater than zero")

    if max_total_chars <= 0:
        raise ValueError("max_total_chars must be greater than zero")

    processed_files = []
    skipped_files = []
    total_characters = 0

    for changed_file in files:
        filename = changed_file.filename
        patch = changed_file.patch

        # Apply file-type and path filters first
        skip_reason = get_skip_reason(filename, patch)

        if skip_reason:
            skipped_files.append(
                SkippedFile(
                    filename=filename,
                    reason=skip_reason,
                )
            )
            continue

        patch_length = len(patch)

        # Skip an individual file if its diff is too large
        if patch_length > max_file_chars:
            skipped_files.append(
                SkippedFile(
                    filename=filename,
                    reason="File diff exceeds the individual size limit",
                )
            )
            continue

        # Stop accepting files after reaching the file count limit
        if len(processed_files) >= max_files:
            skipped_files.append(
                SkippedFile(
                    filename=filename,
                    reason="Maximum number of files reached",
                )
            )
            continue

        # Check whether adding this file would exceed the total size limit
        if total_characters + patch_length > max_total_chars:
            skipped_files.append(
                SkippedFile(
                    filename=filename,
                    reason="Total diff size limit would be exceeded",
                )
            )
            continue

        # Keep the original ChangedFile object and its metadata
        processed_files.append(changed_file)
        total_characters += patch_length

    return DiffProcessingResult(
        processed_files=processed_files,
        skipped_files=skipped_files,
        total_characters=total_characters,
    )
