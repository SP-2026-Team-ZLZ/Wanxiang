"""Recheck and rebuild Xutao's analysis and the numeric slide inputs."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    commands = [
        ["coursework/task2/error_analysis.py"],
        ["coursework/task3/validate.py"],
        ["coursework/task3/experiments/ablation.py"],
        ["coursework/task3/experiments/site_errors.py"],
        ["-m", "unittest", "discover", "-s", "coursework/tests", "-v"],
        ["coursework/presentation/prepare_deck_data.py"],
    ]
    for args in commands:
        print("Running", " ".join(args), flush=True)
        subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


if __name__ == "__main__": main()
