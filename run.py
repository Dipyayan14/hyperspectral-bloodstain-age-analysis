"""Hyperspectral Bloodstain Age Analysis: A Leave-Scene-Out Validation Study"""
import argparse
import os
from pathlib import Path
import subprocess


def main():
    os.chdir(Path(__file__).resolve().parent)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["setup", "stage1", "stage2", "stage3", "stage4", "assets", "stage6", "seedcheck"])
    args = parser.parse_args()
    if args.stage == "setup":
        subprocess.run(["pwsh", "-NoProfile", "-File", "scripts/setup.ps1"], check=True)
    else:
        import asyncio
        import tempfile
        if os.name == "nt":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        with tempfile.TemporaryDirectory() as cache:
            for name in ("MPLCONFIGDIR", "JUPYTER_RUNTIME_DIR", "IPYTHONDIR", "JUPYTER_CONFIG_DIR"):
                os.environ[name] = str(Path(cache).resolve())
            os.environ["MPLBACKEND"] = "Agg"
            if args.stage == "stage6":
                from src.report import run
            elif args.stage == "assets":
                from src.assets import run
            elif args.stage == "stage1":
                from src.stage1 import run
            elif args.stage == "stage2":
                from src.features import run
            else:
                for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
                    os.environ[name] = "1"
                if args.stage == "seedcheck":
                    from src.seedcheck import run
                elif args.stage == "stage3":
                    from src.models import run
                else:
                    from src.validate import run
            run()
            if args.stage == "stage4":
                from src.closing import render
                render()
            if args.stage == "stage3":
                from src.check_stage3 import verify
                from src.stage3_report import render
                verify()
                render()
        folder = "app_assets" if args.stage == "assets" else args.stage
        if args.stage == "seedcheck":
            folder = "stage7"
        print(f"{args.stage} complete. See results/{folder}.")


if __name__ == "__main__":
    main()
