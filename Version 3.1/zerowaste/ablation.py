import os
import re
import shutil
import subprocess
import sys
import tempfile

#Dependency check

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP_FILES = {"__init__.py", "check.py", "ablation.py"}
IGNORE = shutil.ignore_patterns("__pycache__", "Storage", "*.json", "*.bak")


def project_files() -> list:
    found = []
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", "Storage")]
        for file in files:
            if file.endswith(".py") and file not in SKIP_FILES:
                found.append(os.path.relpath(os.path.join(folder, file), ROOT))
    return sorted(found)


def run_check(project: str) -> str:
    result = subprocess.run(
        [sys.executable, os.path.join(project, "check.py")],
        capture_output=True,
        text=True,
        cwd=project,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        timeout=300,
    )
    return result.stdout + result.stderr


def failed_checks(output: str) -> list:
    return [m.group(1) for m in re.finditer(r"\[FAIL\] (\d)\.", output)]


def broken_modules(output: str, removed: str) -> list:
    """Modules reported by the import check, other than the removed one."""
    removed_name = removed[:-3].replace(os.sep, ".")
    section = re.search(r"\[FAIL\] 2\..*?(?=\n\[|\n\n|\Z)", output, re.S)
    if not section:
        return []
    names = re.findall(r"^\s+- ([\w.]+):", section.group(0), re.M)
    return sorted(n for n in names if n != removed_name)


def ablate(relative_path: str) -> str:
    with tempfile.TemporaryDirectory() as temp:
        copy = os.path.join(temp, "project")
        shutil.copytree(ROOT, copy, ignore=IGNORE)
        os.remove(os.path.join(copy, relative_path))
        return run_check(copy)


def main() -> int:
    files = project_files()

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
        output = ablate(path)
        checks = failed_checks(output)
        dependents = broken_modules(output, path)

        if not checks:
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

    if dead:
        print("Files that nothing depends on:")
        for path in dead:
            print(f"   - {path}")
        return 1

    print("Every file is needed: removing any one of them breaks the project.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
