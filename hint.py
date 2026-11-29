#!/usr/bin/env python3
"""Hints for the TODOs, one at a time, from the idea to the code. In the folder ohm-odometry:

    python3 hint.py              which hints you have opened so far
    python3 hint.py diff 2       the next hint for TODO 2 in diff_drive_node.py
    python3 hint.py mecanum 3    the next hint for TODO 3 in mecanum_drive_node.py
    python3 hint.py E1a          the next hint for TODO E1a in square_node.py
    python3 hint.py diff 2 -r    the hints of diff 2 you already have, again
"""
import sys

from ohm_odometry import hints

if __name__ == "__main__":
    sys.exit(hints.main())
