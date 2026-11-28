"""Helpers for the hidden acceptance tests. The workspace under test comes from WORKSPACE."""
import os
from pathlib import Path

WORKSPACE = Path(os.environ["WORKSPACE"])
SAMPLES = WORKSPACE / "samples"


def report_lines(stdout):
    return dict(line.split(": ", 1) for line in stdout.strip().splitlines())
