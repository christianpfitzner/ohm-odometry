"""The hint ladder behind `python3 hint.py`: three hints per TODO, from the idea to the code.

The texts are in hints.dat next to this file; the hints a group has opened, with the time, in .hints.json
at the root of the repository. A new hint opens only after a try of your own (the placeholder of the
template is gone), and not straight after the last one.
"""
import argparse
import base64
import json
import math
import os
import re
import textwrap
import time
import zlib

PACKAGE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(PACKAGE)
DATA = os.path.join(PACKAGE, "hints.dat")
STATE = os.path.join(ROOT, ".hints.json")
WAIT = 300.0                    # s from one hint of a TODO to the next


def encode(data: dict) -> str:
    """Pack the hint data into the format of hints.dat (zlib-compressed JSON, base64, 76 characters per line).
    The order of the TODOs is kept: it is the order of the overview.

    Args:
        data: {"blocks": {...}, "eggs": {...}}.

    Returns:
        The text of hints.dat.
    """
    raw = zlib.compress(json.dumps(data, ensure_ascii=False).encode("utf-8"), 9)
    return "\n".join(textwrap.wrap(base64.b64encode(raw).decode("ascii"), 76)) + "\n"


def decode(text: str) -> dict:
    """Unpack the text of hints.dat."""
    return json.loads(zlib.decompress(base64.b64decode("".join(text.split()))).decode("utf-8"))


def load(path: str = DATA) -> dict:
    """The hint data: {"blocks": {id: {"title", "levels", "file", "template"}}, "eggs": {name: text}}."""
    with open(path, encoding="ascii") as handle:
        return decode(handle.read())


def load_state(path: str = None) -> dict:
    """{id: [time of hint 1, time of hint 2, ...]} of the hints opened; {} if the file is missing or broken."""
    try:
        with open(path or STATE, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save_state(seen: dict, path: str = None) -> None:
    with open(path or STATE, "w", encoding="utf-8") as handle:
        json.dump(seen, handle, indent=1, sort_keys=True)


def squeeze(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def untouched(entry: dict, root: str = ROOT) -> bool:
    """Whether a TODO still holds the placeholder of the template.

    Args:
        entry: The block of the hint data; "file" is the file in student/, "template" the placeholder lines.
        root: Root of the repository.

    Returns:
        True while every placeholder line is still in the file (spaces do not count).
    """
    try:
        with open(os.path.join(root, "student", entry["file"]), encoding="utf-8") as handle:
            text = squeeze(handle.read())
    except OSError:
        return False
    return all(squeeze(line) in text for line in entry["template"])


def ask(block: str, seen: dict, now: float, data: dict, root: str = ROOT, wait: float = WAIT,
        repeat: bool = False) -> str:
    """What `python3 hint.py <block>` prints; opens the next hint if allowed and notes it in seen.

    Args:
        block: Id of the TODO, e.g. "diff 2".
        seen: {id: [times]} of the opened hints; updated in place.
        now: Current time in s (time.time()).
        data: The hint data, see load.
        root: Root of the repository, to look into student/.
        wait: Seconds between two hints of one TODO.
        repeat: Only show the hints already opened.

    Returns:
        The text to print.
    """
    entry = data["blocks"][block]
    title, levels = entry["title"], entry["levels"]
    times = seen.get(block, [])
    out = [f"{block}: {title}"]
    for i in range(len(times)):
        out.append(f"\n  hint {i + 1} of {len(levels)}\n" + textwrap.indent(levels[i], "    "))
    if repeat:
        if not times:
            out.append(f"\n  no hint opened yet:  python3 hint.py {block}")
        return "\n".join(out)
    if len(times) == len(levels):
        out.append("\n  That was the last hint. Still stuck? Ask your supervisor.")
        return "\n".join(out)
    egg = None
    if times and untouched(entry, root):
        egg = "untouched"
    elif times and now - times[-1] < wait:
        egg = "wait"
    if egg:
        left = math.ceil(wait - (now - times[-1]))
        out.append("\n" + textwrap.indent(data["eggs"][egg].format(
            block=block, file=entry["file"], level=len(times) + 1, previous=len(times),
            wait=f"{left // 60}:{left % 60:02d} min"), "  "))
        return "\n".join(out)
    seen[block] = times = times + [now]
    out.append(f"\n  hint {len(times)} of {len(levels)}\n" + textwrap.indent(levels[len(times) - 1], "    "))
    if len(times) < len(levels):
        out.append(f"\n  (python3 hint.py {block} again for hint {len(times) + 1})")
    return "\n".join(out)


def overview(seen: dict, data: dict) -> str:
    """List of all TODOs with the number of hints opened."""
    rows = ["Hints opened so far:", ""]
    for block, entry in data["blocks"].items():
        n, total = len(seen.get(block, [])), len(entry["levels"])
        rows.append(f"  {block:10} {'#' * n}{'.' * (total - n)}  {entry['title']}")
    rows += ["", "python3 hint.py diff 2       the next hint for TODO 2 in diff_drive_node.py",
             "python3 hint.py diff 2 -r    the hints of it you already have, again"]
    return "\n".join(rows)


def find(words: list, data: dict):
    """The id of the TODO the words name: 'diff 2', 'Diff 2', 'mecanum4', 'e1a', ... or None."""
    wanted = re.sub(r"\s+", "", " ".join(words)).lower().removeprefix("todo")
    for block in data["blocks"]:
        if re.sub(r"\s+", "", block).lower() == wanted:
            return block
    return None


def main(argv=None) -> int:
    """Command line of hint.py."""
    ap = argparse.ArgumentParser(prog="hint.py", description="Hints for the TODOs, one at a time.")
    ap.add_argument("block", nargs="*", help="the TODO: diff 1 to diff 4, mecanum 1 to mecanum 4, E1a, ...")
    ap.add_argument("-r", "--repeat", action="store_true", help="show the hints you have, open no new one")
    args = ap.parse_args(argv)
    data, seen = load(), load_state()
    if not args.block:
        print(overview(seen, data))
        return 0
    block = find(args.block, data)
    if block is None:
        ap.error(f"no TODO {' '.join(args.block)!r}; the TODOs are " + ", ".join(data["blocks"]))
    print(ask(block, seen, time.time(), data, repeat=args.repeat))
    save_state(seen)
    return 0
