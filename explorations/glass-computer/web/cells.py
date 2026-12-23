"""Prints what the page needs to know about the standard cells, as JSON:
type -> description, pins, and the stages (output = NOT expression).

    .venv/bin/python web/cells.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hw"))
from cells import CELLS, fets  # noqa: E402

print(json.dumps({c.name: {"desc": c.desc, "inputs": c.inputs, "outputs": c.outputs, "inout": c.inout,
                           "seq": c.seq, "stages": c.stages, "transistors": len(fets(c))} for c in CELLS.values()}))
