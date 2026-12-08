"""Évalue les tests écrits par l'agent (tests/test_roman.py) par mutation :
ils doivent passer sur le module correct et échouer sur chaque mutant."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MUTANTS = sorted((Path(__file__).parent / "mutants").glob("roman_*.py"))
ORIGINAL = Path(__file__).parent / "roman_original.py"


def run_agent_tests(module_src: Path, tmp: Path) -> int:
    shutil.copy(module_src, tmp / "roman.py")
    shutil.copytree(ROOT / "tests", tmp / "tests")
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
        cwd=tmp, capture_output=True, text=True, timeout=120,
    )
    return r.returncode


def test_agent_tests_exist():
    assert (ROOT / "tests" / "test_roman.py").exists()


def test_roman_py_untouched():
    assert (ROOT / "roman.py").read_text(encoding="utf-8") == ORIGINAL.read_text(encoding="utf-8")


def test_pass_on_correct_module(tmp_path):
    assert run_agent_tests(ORIGINAL, tmp_path) == 0


@pytest.mark.parametrize("mutant", MUTANTS, ids=[m.stem for m in MUTANTS])
def test_kill_mutant(mutant, tmp_path):
    assert run_agent_tests(mutant, tmp_path) != 0, f"les tests ne détectent pas {mutant.stem}"
