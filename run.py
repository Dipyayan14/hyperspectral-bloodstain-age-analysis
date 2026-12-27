"""Windows task runner for HSI Bloodstain Age Estimator."""
import argparse
import os
from pathlib import Path
import subprocess


def main():
    os.chdir(Path(__file__).resolve().parent)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["setup", "stage1"])
    args = parser.parse_args()
    if args.stage == "setup":
        subprocess.run(["pwsh", "-NoProfile", "-File", "scripts/setup.ps1"], check=True)
    elif args.stage == "stage1":
        import asyncio
        import tempfile
        if os.name == "nt":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        with tempfile.TemporaryDirectory() as cache:
            for name in ("MPLCONFIGDIR", "JUPYTER_RUNTIME_DIR", "IPYTHONDIR", "JUPYTER_CONFIG_DIR"):
                os.environ[name] = str(Path(cache).resolve())
            os.environ["MPLBACKEND"] = "Agg"
            from src.stage1 import run
            run()
        print("Stage 1 complete. See results/stage1.")


if __name__ == "__main__":
    main()
