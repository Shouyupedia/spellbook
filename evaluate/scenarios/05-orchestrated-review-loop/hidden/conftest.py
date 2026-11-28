import os
import subprocess
import sys

import pytest

from _hidden_support import WORKSPACE


@pytest.fixture
def cli():
    def run(*args):
        env = dict(os.environ, PYTHONPATH=str(WORKSPACE), PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, "-m", "invoicer.cli", *map(str, args)],
            cwd=WORKSPACE, env=env, capture_output=True, text=True, timeout=60,
        )
    return run
