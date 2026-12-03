"""Build versioned, locally verified model archives for the workbench and robust experiment."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "configs/active_capture_20261201/app-models.json"
ROBUST = "runs/robust_certifiable_20261202"
AUDIT = f"{ROBUST}/five-benchmark-audit.json"
ROBUST_WEIGHTS = {
    "robust_b0": "runs/robust_backbone_20261202/best.pt",
    "robust_resglobal": f"{ROBUST}/resglobal/best.pt",
    "robust_resdisc": f"{ROBUST}/resdisc/best.pt",
}
MODEL_GUIDE = "models/README.en.md"


def file_hash(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_bundle(output, name, paths, commit, details, *, source_root=ROOT):
    files = {
        path: {"sha256": file_hash(source_root / path), "bytes": (source_root / path).stat().st_size}
        for path in sorted(set(paths))
    }
    for item in details.get("artifacts", {}).values():
        if "sha256" in item and files[item["path"]]["sha256"] != item["sha256"]:
            raise ValueError(f"Checkpoint does not match the frozen configuration: {item['path']}")
    manifest = {"source_commit": commit, **details, "files": files}
    destination = output / f"{name}.zip"
    with tempfile.TemporaryDirectory(dir=output) as staging:
        archive = Path(staging) / destination.name
        with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=3) as bundle:
            for path in files:
                bundle.write(source_root / path, path)
            bundle.writestr(f"{name}.manifest.json", json.dumps(manifest, indent=2) + "\n")
        with ZipFile(archive) as bundle:
            for path, record in files.items():
                with bundle.open(path) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]:
                        raise ValueError(f"Archive verification failed for {path}")
        archive.replace(destination)
    print(f"{destination.name} ({destination.stat().st_size:,} bytes)")
    return f"{file_hash(destination)}  {destination.name}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / ".build" / "model-release-20261203")
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    workbench = json.loads((ROOT / CONFIG).read_text(encoding="utf-8"))
    audit = json.loads((ROOT / AUDIT).read_text(encoding="utf-8"))
    workbench_paths = [item["path"] for item in workbench["artifacts"].values()]
    robust_metadata = [
        "runs/robust_backbone_20261202/training-summary.json",
        f"{ROBUST}/resglobal/training-summary.json",
        f"{ROBUST}/resdisc/training-summary.json",
        f"{ROBUST}/human-review-triage-summary.json",
    ]
    checksums = [
        write_bundle(output, "eye-sentinel-workbench-20261203",
                     [*workbench_paths, CONFIG, "app/requirements.txt", MODEL_GUIDE], commit,
                     {"purpose": "Local capture workbench", "config": CONFIG, "artifacts": workbench["artifacts"]}),
        write_bundle(output, "eye-sentinel-robust-research-20261203",
                     [*ROBUST_WEIGHTS.values(), *robust_metadata, AUDIT, MODEL_GUIDE], commit,
                     {"purpose": "Robust screening research checkpoints",
                      "artifacts": {name: {"path": path} for name, path in ROBUST_WEIGHTS.items()},
                      "selected_updates": {name: audit["checkpoints"][name] for name in ("robust_resglobal", "robust_resdisc")},
                      "research_thresholds": audit["benchmark1_clean"]["shared_thresholds"],
                      "alpha_max": audit["alpha_max"]}),
    ]
    (output / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="ascii")
    print(output)


if __name__ == "__main__":
    main()
