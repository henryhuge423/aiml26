"""Build one standalone Eye Sentinel application ZIP from the frozen robust workbench artifacts."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from package_model_release import ROOT, write_bundle
from export_demo_inference import export_inference_weights

ROBUST_CONFIG = "configs/robust_workbench_20261203/app-models.json"
TEMPLATE = ROOT / "tools/demo_bundle"
APPLICATION_FILES = (
    "app/__init__.py",
    "app/capture_inference.py",
    "app/compact_hist.py",
    "app/server.py",
    "app/static/index.html",
    "app/static/landing.html",
    "app/static/website.js",
    "app/static/demo-data.js",
    "app/static/app.js",
    "app/static/style.css",
    "app/static/active.css",
    "app/static/website.css",
    "app/static/locale.css",
    "app/static/locale.js",
    "training/__init__.py",
    "training/active_capture.py",
    "training/capture_quality.py",
    "training/disc_location.py",
    "training/disc_regions.py",
    "training/triage.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / ".build/eye-sentinel-slim")
    parser.add_argument("--config", default=ROBUST_CONFIG)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with tempfile.TemporaryDirectory(dir=output) as staged:
        bundle_root = Path(staged)
        for path in APPLICATION_FILES:
            destination = bundle_root / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, destination)
        shutil.copyfile(ROOT / "app/compact_inference.py", bundle_root / "app/inference.py")
        config = export_inference_weights(bundle_root, ROOT / args.config)
        config_path = bundle_root / args.config
        config_path.parent.mkdir(parents=True)
        config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        for filename in ("README.md", "Start Demo.cmd", "start_demo.py", "requirements.txt"):
            shutil.copyfile(TEMPLATE / filename, bundle_root / filename)
        site = bundle_root / "app/static"
        for directory in ("demo-assets", "workbench-samples"):
            shutil.copytree(ROOT / "app/static" / directory, site / directory)
        files = [file.relative_to(bundle_root).as_posix() for file in bundle_root.rglob("*") if file.is_file()]
        checksum = write_bundle(
            output,
            "eye-sentinel-demo",
            files,
            commit,
            {
                "purpose": "Standalone local capture, robust Stage-2 screening, and 10% triage demo",
                "model_config": args.config,
                "artifacts": config["artifacts"],
                "demo_images": "Real retinal photographs for live analysis and same-eye replay",
            },
            source_root=bundle_root,
        )
    (output / "SHA256SUMS.txt").write_text(checksum + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
