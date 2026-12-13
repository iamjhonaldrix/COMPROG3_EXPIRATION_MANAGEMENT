"""
Checks, in order:
  1. Syntax        - every .py file compiles.
  2. Imports       - every module imports, so no circular or broken imports.
  3. Names         - no function uses a name that is not defined or imported.
  4. Layers        - core -> services -> features -> main (no upward imports).
  5. Smoke test    - runs the real app on a temporary data folder with scripted input and confirms it exits cleanly.
"""

import ast
import builtins
import importlib
import os
import subprocess
import sys
import symtable
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
LAYERS = {"core": 0, "services": 1, "features": 2}  # main.py is layer 3
SKIPPED_FOLDERS = ("__pycache__", "Storage", "data")

failures = []


def report(name: str, problems: list) -> None:
    if problems:
        print(f"[FAIL] {name}")
        for problem in problems:
            print(f"       - {problem}")
        failures.append(name)
    else:
        print(f"[ OK ] {name}")


def python_files() -> list:
    found = []
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIPPED_FOLDERS]
        for file in files:
            if file.endswith(".py") and file != os.path.basename(__file__):
                found.append(os.path.join(folder, file))
    return sorted(found)


def module_name(path: str) -> str:
    relative = os.path.relpath(path, ROOT)[:-3]
    return relative.replace(os.sep, ".")


def layer_of(module: str) -> int:
    top = module.split(".")[0]
    return LAYERS.get(top, 3)


# ---------------------------------------------------------------- 1. syntax

def check_syntax(files: list) -> list:
    problems = []
    for path in files:
        try:
            compile(open(path, encoding="utf-8").read(), path, "exec")
        except SyntaxError as error:
            problems.append(f"{os.path.relpath(path, ROOT)}, line {error.lineno}: {error.msg}")
    return problems


# --------------------------------------------------------------- 2. imports

def check_imports(files: list) -> list:
    problems = []
    sys.path.insert(0, ROOT)
    for path in files:
        name = module_name(path)
        if name.endswith("__init__"):
            continue
        try:
            importlib.import_module(name)
        except Exception as error:
            problems.append(f"{name}: {type(error).__name__}: {error}")
    return problems


# ----------------------------------------------------------------- 3. names

def undefined_globals(path: str) -> list:
    source = open(path, encoding="utf-8").read()
    table = symtable.symtable(source, path, "exec")
    module_names = {s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported()}
    known = module_names | set(dir(builtins)) | {"__name__", "__file__"}
    missing = set()

    def walk(scope):
        for symbol in scope.get_symbols():
            if scope is not table and symbol.is_global() and symbol.is_referenced():
                if symbol.get_name() not in known:
                    missing.add(symbol.get_name())
        for child in scope.get_children():
            walk(child)

    walk(table)
    return sorted(missing)


def check_names(files: list) -> list:
    problems = []
    for path in files:
        try:
            names = undefined_globals(path)
        except SyntaxError:
            continue  # already reported by the syntax check
        for name in names:
            problems.append(f"{os.path.relpath(path, ROOT)}: '{name}' is used but never defined or imported")
    return problems


# ----------------------------------------------------------------- 4. layers

def check_layers(files: list) -> list:
    problems = []
    for path in files:
        name = module_name(path)
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except SyntaxError:
            continue  # already reported by the syntax check
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                target = node.module
                if target.split(".")[0] in LAYERS and layer_of(target) > layer_of(name):
                    problems.append(f"{name} imports {target} (a higher layer)")
    return problems


# ------------------------------------------------------------- 5. smoke test

# Each script starts at the login screen and ends with "0" (exit).
SMOKE_SCRIPTS = {
    "admin first login and logout": ["admin", "admin", "newpass1", "newpass1", "0", "0"],
    "super admin menus": [
        "superadmin", "superadmin", "newpass1", "newpass1", "1", "3", "4", "", "0", "0",
    ],
    "customer register, browse, logout": [
        "", "y", "1", "smoke_customer", "secret1", "secret1", "09171234567", "Manila",
        "1", "", "", "0", "0", "0",
    ],
    "customer phone and documents": [
        "", "y", "1", "smoke_three", "secret1", "secret1", "09171234567", "Manila",
        "4", "09179999999", "5", "0", "0", "0",
    ],
    "store owner documents": [
        "", "y", "2", "smoke_store", "secret1", "secret1", "09171234567", "Manila",
        "Smoke Store", "5", "09179999999", "6", "9", "0", "0", "0",
    ],
    "password mismatch is retried": [
        "", "y", "1", "smoke_two", "secret1", "wrong99", "secret1", "secret1",
        "09171234567", "Manila", "0", "0",
    ],
    "bad input is rejected": ["nobody", "n", "admin", "wrongpass", "0"],
}


def run_smoke(inputs: list) -> list:
    problems = []
    with tempfile.TemporaryDirectory() as workdir:
        env = dict(
            os.environ,
            PYTHONPATH=ROOT,
            PYTHONDONTWRITEBYTECODE="1",
            ZEROWASTE_DATA_DIR=workdir,  # keeps the test away from real records
        )
        try:
            result = subprocess.run(
                [sys.executable, os.path.join(ROOT, "main.py")],
                input="\n".join(inputs) + "\n",
                capture_output=True,
                text=True,
                cwd=workdir,
                env=env,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            return ["timed out (the app probably kept waiting for input)"]

        if result.returncode != 0:
            last = result.stderr.strip().splitlines()[-1:] or ["unknown error"]
            problems.append(f"crashed: {last[0]}")
        elif "Traceback" in result.stderr:
            problems.append("printed a traceback")
    return problems


def check_smoke() -> list:
    problems = []
    for label, inputs in SMOKE_SCRIPTS.items():
        for problem in run_smoke(inputs):
            problems.append(f"{label}: {problem}")
    return problems


# ---------------------------------------------------------------------- main

def main() -> int:
    files = python_files()
    print(f"Checking {len(files)} files in {ROOT}\n")

    report("1. Syntax", check_syntax(files))
    report("2. Imports (no circular or broken imports)", check_imports(files))
    report("3. Names (nothing undefined)", check_names(files))
    report("4. Layers (core -> services -> features -> main)", check_layers(files))
    report("5. Smoke test (app runs end to end)", check_smoke())

    print()
    if failures:
        print(f"{len(failures)} check(s) failed.")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
