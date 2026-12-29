"""A termaid that misbehaves on cue, so the render limits never rest on an upstream bug."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

#: Never returns, and grows resident memory at up to 330 MB/s.
RUNAWAY = "flowchart TD\n  A[runaway] --> B"
#: Never returns, at constant memory: only the time limit can end it.
ENDLESS = "flowchart TD\n  A[endless] --> B"

# Imported by the worker as ``termaid``: it hands over to the real package, which
# replaces it in sys.modules, and wraps the one function the worker calls.
_SHIM = """
import sys, time
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != here]
del sys.modules["termaid"]
import termaid

real = termaid.render_rich

def render_rich(source, *args, **kwargs):
    held = []
    while "A[runaway]" in source:
        held.append(b"\\x01" * (1 << 20))
        time.sleep(0.003)
    while "A[endless]" in source:
        pass
    return real(source, *args, **kwargs)

termaid.render_rich = render_rich
"""


def install(directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Workers started from here on import the shim; every other source draws as usual."""
    (directory / "termaid.py").write_text(_SHIM, encoding="utf-8")
    inherited = os.environ.get("PYTHONPATH")
    path = os.pathsep.join([str(directory), *([inherited] if inherited else [])])
    monkeypatch.setenv("PYTHONPATH", path)
