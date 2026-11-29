"""Tests of python3 hint.py: the hints fit the TODOs of the templates. No ROS needed.

    python3 -m pytest test/test_hints.py -q
"""
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ohm_odometry import hints                                 # noqa: E402

DATA = hints.load()


def test_every_todo_of_the_templates_has_three_hints():
    todos = {"diff_drive_node.py": 4, "mecanum_drive_node.py": 4, "square_node.py": 2, "goto_node.py": 3}
    files = [entry["file"] for entry in DATA["blocks"].values()]
    assert {f: files.count(f) for f in todos} == todos
    for block, entry in DATA["blocks"].items():
        assert len(entry["levels"]) == 3, block
        assert all(level.strip() for level in entry["levels"]), block


@pytest.mark.parametrize("block", list(DATA["blocks"]))
def test_the_template_counts_as_untouched(block):
    assert hints.untouched(DATA["blocks"][block], ROOT)


@pytest.mark.parametrize("block", list(DATA["blocks"]))
def test_a_try_of_your_own_counts(block, tmp_path):
    shutil.copytree(os.path.join(ROOT, "student"), tmp_path / "student")
    entry = DATA["blocks"][block]
    path = tmp_path / "student" / entry["file"]
    text = path.read_text(encoding="utf-8")
    first = entry["template"][0]
    if "\n" in first:                         # the docstring right above the return: a line in between
        tried = first.replace("\n", "\n    dphi = omega * dt\n", 1)
    else:
        tried = first.replace("0.0", "1.0").replace('"TODO"', '"/x"')
    path.write_text(text.replace(first, tried, 1), encoding="utf-8")
    assert not hints.untouched(entry, str(tmp_path))


def test_the_next_hint_needs_a_try_and_five_minutes(tmp_path):
    shutil.copytree(os.path.join(ROOT, "student"), tmp_path / "student")
    seen = {}
    first = hints.ask("diff 2", seen, 1000.0, DATA, root=str(tmp_path))
    assert "hint 1 of 3" in first and len(seen["diff 2"]) == 1
    assert "placeholder" in hints.ask("diff 2", seen, 2000.0, DATA, root=str(tmp_path))
    path = tmp_path / "student" / "diff_drive_node.py"
    path.write_text(path.read_text(encoding="utf-8").replace("w_left = 0.0", "w_left = v / R"), encoding="utf-8")
    assert "opens in 3:20 min" in hints.ask("diff 2", seen, 1100.0, DATA, root=str(tmp_path))
    assert "hint 2 of 3" in hints.ask("diff 2", seen, 1300.0, DATA, root=str(tmp_path))
    assert len(seen["diff 2"]) == 2


@pytest.mark.parametrize("words", [["diff", "2"], ["Diff2"], ["TODO", "diff", "2"]])
def test_the_ways_to_name_a_todo(words):
    assert hints.find(words, DATA) == "diff 2"
    assert hints.find(["e1a"], DATA) == "E1a"
    assert hints.find(["diff", "9"], DATA) is None


def test_hint_py_lists_the_todos_in_the_order_of_the_lab(tmp_path):
    out = subprocess.run([sys.executable, os.path.join(ROOT, "hint.py")], capture_output=True, text=True,
                         cwd=ROOT, env={**os.environ, "HOME": str(tmp_path)})
    assert out.returncode == 0, out.stderr
    rows = [line.split()[0] for line in out.stdout.splitlines() if line.startswith("  ")]
    assert rows[:2] == ["diff", "diff"] and rows[-1] == "E2c"
