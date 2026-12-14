
"""
Perform an ablation test to identify potentially unused Python files.

Each Python file is temporarily removed from a project copy.
The dependency checks are then executed to determine whether
removing that file causes any part of the project to fail.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile


# ============================================================ DEPENDENCY CHECK ============================================================
# Identify whether each Python file is needed by the project.

# Locate the project directory.
ROOT = os.path.dirname(os.path.abspath(__file__))

# These files are excluded because they are testing or initialization files.
SKIP_FILES = {"__init__.py", "check.py", "ablation.py"}

# Exclude generated files and stored application data when copying the project.
IGNORE = shutil.ignore_patterns("__pycache__", "Storage", "*.json", "*.bak")


def project_files() -> list:
    """Collect Python files that will be tested individually."""
    found = []

    for folder, dirs, files in os.walk(ROOT):
        # Skip folders that contain generated files or application data.
        dirs[:] = [d for d in dirs if d not in ("__pycache__", "Storage")]

        for file in files:
            if file.endswith(".py") and file not in SKIP_FILES:
                found.append(os.path.relpath(os.path.join(folder, file), ROOT))

    return sorted(found)


def run_check(project: str) -> str:
    """Run check.py inside the specified project directory."""

    result = subprocess.run(
        [sys.executable, os.path.join(project, "check.py")],
        capture_output=True,
        text=True,
        cwd=project,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        timeout=300,
    )

    # Combine standard output and error output for analysis.
    return result.stdout + result.stderr


def failed_checks(output: str) -> list:
    """Extract the numbers of failed checks from the test output."""

    return [m.group(1) for m in re.finditer(r"\[FAIL\] (\d)\.", output)]


def broken_modules(output: str, removed: str) -> list:
    """Identify modules that fail the import check after a file is removed."""

    removed_name = removed[:-3].replace(os.sep, ".")

    # Extract the output belonging to the import check.
    section = re.search(r"\[FAIL\] 2\..*?(?=\n\[|\n\n|\Z)", output, re.S)

    if not section:
        return []

    # Exclude the module that was intentionally removed.
    names = re.findall(r"^\s+- ([\w.]+):", section.group(0), re.M)
    return sorted(n for n in names if n != removed_name)


def ablate(relative_path: str) -> str:
    """Remove one file from a temporary project copy and run the checks."""

    with tempfile.TemporaryDirectory() as temp:
        copy = os.path.join(temp, "project")

        # Copy the project without generated files and stored data.
        shutil.copytree(ROOT, copy, ignore=IGNORE)

        # Remove the selected file from the temporary copy only.
        os.remove(os.path.join(copy, relative_path))

        return run_check(copy)


def main() -> int:
    """Run the baseline check and test every eligible Python file."""

    files = project_files()

    # Confirm that the original project passes before testing individual files.
    print("Baseline: checking the full project first...")
    baseline = run_check(ROOT)

    if failed_checks(baseline):
        print("[FAIL] The full project fails check.py. Fix that before running ablation.\n")
        print(baseline)
        return 1

    print("[ OK ] Full project passes.\n")

    print(f"Removing each of {len(files)} files one at a time:\n")
    dead = []

    for path in files:
        # Run the checks after removing the current file.
        output = ablate(path)
        checks = failed_checks(output)
        dependents = broken_modules(output, path)

        if not checks:
            # No check failed, so the file may not be required.
            dead.append(path)
            print(f"{path}\n   NOTHING BREAKS - possibly dead code\n")
            continue

        print(path)
        print(f"   caught by checks : {', '.join(checks)}")

        if dependents:
            print(f"   modules that break ({len(dependents)}): {', '.join(dependents)}")
        else:
            print("   modules that break: none directly (only the app run fails)")

        print()

    # Report files that can be removed without causing a detected failure.
    if dead:
        print("Files that nothing depends on:")
        for path in dead:
            print(f"   - {path}")
        return 1

    print("Every file is needed: removing any one of them breaks the project.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
