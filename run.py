"""Windows task runner for HSI Bloodstain Age Estimator."""
import argparse
import os
from pathlib import Path
import subprocess


def main():
    os.chdir(Path(__file__).resolve().parent)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["setup"])
    args = parser.parse_args()
    if args.stage == "setup":
        subprocess.run(["pwsh", "-NoProfile", "-File", "scripts/setup.ps1"], check=True)


if __name__ == "__main__":
    main()
