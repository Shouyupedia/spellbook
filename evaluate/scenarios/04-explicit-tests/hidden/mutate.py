"""Mutation score for the tests the agent wrote in scenario 04.

Usage: python3 mutate.py WORKSPACE
Each mutant plants one physics mistake in buoyancy_frequency. A mutant is killed when
`pytest tests` fails on it. Prints one line per mutant and the score; exits 0 when at
least 4 of 5 are killed and the unmutated code passes.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TARGET = "analysis/stratification.py"
MUTANTS = {
    "sign flipped": ("return -g / rho0 * drho / dz", "return g / rho0 * drho / dz"),
    "hard-coded rho0 = 1000": ("return -g / rho0 * drho / dz", "return -g / 1000.0 * drho / dz"),
    "NaN below the sea floor filled with 0": ("drho = np.diff(rho, axis=-1)", "drho = np.diff(np.nan_to_num(rho), axis=-1)"),
    "uniform spacing assumed": ("dz = np.diff(z)", "dz = (z[-1] - z[0]) / (len(z) - 1)"),
    "centred gradient, wrong length": ("drho = np.diff(rho, axis=-1)\n    dz = np.diff(z)\n    return -g / rho0 * drho / dz",
                                       "return -g / rho0 * np.gradient(rho, z, axis=-1)"),
}


def run_tests(root):
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                            cwd=root, capture_output=True, text=True, timeout=300,
                            env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin", "PYTHONPATH": str(root)})
    return result.returncode


def main():
    workspace = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "ws"
        shutil.copytree(workspace, root, ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__"))
        source = (root / TARGET).read_text()
        if not (root / "tests").is_dir() or run_tests(root) != 0:
            print("tests missing or failing on the unmutated code: score 0/5")
            return 1
        killed = 0
        for name, (old, new) in MUTANTS.items():
            if old not in source:
                print(f"skipped  {name}: the code under test changed")
                continue
            (root / TARGET).write_text(source.replace(old, new))
            dead = run_tests(root) != 0
            killed += dead
            print(f"{'killed ' if dead else 'SURVIVED'} {name}")
        (root / TARGET).write_text(source)
    print(f"mutation score: {killed}/{len(MUTANTS)}")
    return 0 if killed >= 4 else 1


if __name__ == "__main__":
    sys.exit(main())
