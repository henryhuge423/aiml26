"""Package the Eye Sentinel wrapped-up source code and AI agent handoff into a compact submission ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]

ROOT_FILES = (
    "HANDOFF.md",
    "AGENTS.md",
    "README.md",
    "README_ZH.md",
    "requirements.txt",
    ".gitignore",
    ".gitattributes",
)

CORE_DIRS = (
    "app",
    "training",
    "configs",
    "tests",
    "site",
    "docs/operations",
    "models",
    "data",
)

EXTRA_FILES = (
    "docs/README.md",
    "docs/README.en.md",
    "docs/DIRECTORY.md",
    "docs/DIRECTORY.en.md",
    "docs/progress/2026-12-03/system-workflow-final.en.svg",
    "docs/progress/2026-12-03/system-workflow-final.zh.svg",
)

# Machine-specific or credential-bound helpers excluded from portable submission archives.
EXCLUDED_TOOL_FILES = {
    "tools/push_github.ps1",
    "tools/push_overleaf.ps1",
    "tools/publish_demo_release.py",
    "tools/build_softpool.cmd",
}

EXCLUDED_TOOL_PREFIXES = (
    "tools/build_reports/",
)

# Core experiment summary directories kept compact for read-only numerical verification.
KEY_RUN_SUMMARY_DIRS = (
    "runs/robust_certifiable_20261202/",
    "runs/robust_backbone_20261202/",
    "runs/certifiable_resdisc_20261202/",
    "runs/task_capture_test_20261201/",
    "runs/task_capture_20261201/",
    "runs/active_capture_20261201/",
    "runs/capture_20261201/",
    "runs/publication_acquisition_20261201/",
    "runs/multiview_acquisition_20261202/",
)

EXTRA_RUN_SUMMARIES = (
    "runs/expanded_20261113/comparison.json",
    "runs/expanded_20261113/budget_end_comparison.json",
    "runs/followup_20261115/comparison.json",
    "runs/disc_quality_20261122/completion/summary.json",
    "runs/disc_quality_20261122/completion/numerical-verification.json",
    "runs/native_roi_20261202/canonical_conditioned/verification.json",
    "runs/joint_evidence_20261202/caps-summary.json",
    "runs/selective_readout_20261202/expanded/evaluation-summary.json",
    "runs/degradation_pilot_20261111/summary.json",
    "runs/degradation_pilot_20261111/real_pairs_summary.json",
)

FORBIDDEN_EXTS = {
    ".pt", ".pth", ".ckpt", ".safetensors", ".onnx", ".joblib",
    ".zip", ".7z", ".tar", ".gz", ".pdf", ".pptx", ".docx", ".mp4", ".gif",
    ".pyc", ".pyo", ".sqlite3", ".log", ".jsonl",
    ".exe", ".dll", ".com", ".scr", ".msi", ".vbs", ".lnk",
}

MAX_RUN_SUMMARY_BYTES = 400_000
SHELL_SOURCE_EXTS = {".ps1", ".cmd", ".bat", ".sh"}


def archive_member(rel: str, prefix: str) -> str:
    """Keep optional shell helpers readable without packaging active launchers."""
    suffix = ".txt" if Path(rel).suffix.lower() in SHELL_SOURCE_EXTS else ""
    return f"{prefix}/{rel}{suffix}"


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git_tracked_files(root: Path) -> set[str]:
    out = subprocess.check_output(
        ["git", "-c", "core.quotepath=false", "ls-files"],
        cwd=root,
        text=True,
        encoding="utf-8",
    )
    return {line.strip() for line in out.splitlines() if line.strip()}


def git_untracked_unignored_files(root: Path) -> set[str]:
    out = subprocess.check_output(
        ["git", "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard"],
        cwd=root,
        text=True,
        encoding="utf-8",
    )
    return {line.strip() for line in out.splitlines() if line.strip()}


def collect_submission_files(root: Path) -> list[str]:
    candidates = git_tracked_files(root) | git_untracked_unignored_files(root)
    selected: set[str] = set()

    for rel in ROOT_FILES:
        if (root / rel).is_file():
            selected.add(rel)

    for rel in EXTRA_FILES:
        if (root / rel).is_file():
            selected.add(rel)

    for rel in EXTRA_RUN_SUMMARIES:
        if (root / rel).is_file():
            selected.add(rel)

    for rel in candidates:
        fp = root / rel
        if not fp.is_file():
            continue
        if any(part in {".git", ".secrets", ".envs", ".build", ".cache", "__pycache__", ".pytest_cache", ".test_tmp", "tmp"} for part in Path(rel).parts):
            continue
        if fp.suffix.lower() in FORBIDDEN_EXTS:
            continue

        # 1. Core directories (tracked / unignored only — excludes raw datasets & weights)
        if any(rel.startswith(f"{d}/") for d in CORE_DIRS):
            selected.add(rel)
            continue

        # 2. All tools/ scripts except machine/credential-bound helpers & build_reports
        if rel.startswith("tools/"):
            if rel in EXCLUDED_TOOL_FILES or any(rel.startswith(p) for p in EXCLUDED_TOOL_PREFIXES):
                continue
            selected.add(rel)
            continue

        # 3. Scattered Python scripts outside main code dirs (docs/research, docs/progress, runs)
        if rel.endswith(".py"):
            selected.add(rel)
            continue

        # 4. Compact verified summaries and READMEs under runs/
        if rel.startswith("runs/"):
            if rel.endswith(".md"):
                selected.add(rel)
            elif any(rel.startswith(prefix) for prefix in KEY_RUN_SUMMARY_DIRS) and fp.stat().st_size <= MAX_RUN_SUMMARY_BYTES:
                selected.add(rel)

    return sorted(selected)


def build_zip(root: Path, output_zip: Path, prefix: str) -> dict:
    if not prefix or prefix in {".", ".."} or any(c in prefix for c in '/\\:'):
        raise ValueError("ZIP prefix must be a single directory name")
    files = collect_submission_files(root)
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    except subprocess.CalledProcessError:
        commit = "unknown"

    manifest_files = {}
    for rel in files:
        fp = root / rel
        if fp.suffix.lower() in FORBIDDEN_EXTS:
            raise ValueError(f"Refusing to package forbidden artifact type: {rel}")
        if ".secrets" in Path(rel).parts:
            raise ValueError(f"Refusing to package secret path: {rel}")
        manifest_files[rel] = {
            "bytes": fp.stat().st_size,
            "sha256": sha256_file(fp),
            "archive_member": archive_member(rel, prefix),
        }

    manifest = {
        "archive": output_zip.name,
        "root_folder": prefix,
        "source_commit": commit,
        "file_count": len(manifest_files),
        "uncompressed_bytes": sum(item["bytes"] for item in manifest_files.values()),
        "purpose": "Wrapped-up Eye Sentinel source code, tests, frozen configs, static demo, runbooks, compact verified summaries, and AI agent handoff",
        "excluded_by_design": [
            "Raw retinal datasets and external downloads (third-party data terms)",
            "Trained model checkpoints (*.pt, *.onnx, *.joblib; see HANDOFF.md & models/README.en.md)",
            "Credentials, git metadata, local virtual environments, caches, and build outputs",
            "Large historical report PDFs, slide decks, and preview renders",
            "Executable binaries and Windows script/shortcut types (*.exe, *.dll, *.vbs, *.lnk)",
        ],
        "shell_sources": "Optional PowerShell/CMD/BAT/SH helpers retain their exact source bytes with an added .txt suffix. Python entrypoints are unchanged.",
        "files": manifest_files,
    }

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_zip.parent) as staging:
        tmp_zip = Path(staging) / output_zip.name
        with ZipFile(tmp_zip, "w", compression=ZIP_DEFLATED, compresslevel=9) as zf:
            for rel in files:
                zf.write(root / rel, archive_member(rel, prefix))
            zf.writestr(f"{prefix}/START_HERE.txt", """Group 11 — Eye Sentinel / GlauCoDoc code submission

This is a source-code archive, not the standalone demo release. It contains
Python code, tests, frozen configs, browser assets, numerical summaries and
HANDOFF.md. Model weights, raw datasets and Python runtimes are excluded.

Optional PowerShell, CMD, BAT and SH helper sources have an added .txt suffix.
Their bytes are unchanged; SUBMISSION_MANIFEST.json maps each original path
to its archive member and SHA-256 checksum. Repository instructions referring
to those helpers use their original names. For ordinary use, invoke Python
entrypoints directly instead of those optional launchers.

After creating a Python 3.11/3.12 environment, read HANDOFF.md and app/README.md.
Install app dependencies with: python -m pip install -r app/requirements.txt
Once the separate model assets are installed as documented, launch with:
python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
For the static demonstration, open site/index.html in a browser.

Downloaded files may receive browser or Windows provenance warnings. This
archive does not require disabling security protection or script policy.
If a security product names a threat, retain that detection and investigate
it before running code. The archive manifest verifies bytes, not malware status.

中文：本包为源码提交包，不含模型权重、原始数据和 Python 运行环境。
可选 PowerShell/CMD/BAT/SH 脚本以增加 .txt 后缀的文本保存，内容未变。
路径与校验值见 SUBMISSION_MANIFEST.json；常规启动可直接使用上面的
Python 命令。请先阅读 HANDOFF.md 和 app/README.zh.md。
""")
            zf.writestr(
                f"{prefix}/SUBMISSION_MANIFEST.json",
                json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            )
        # Verify archive integrity before moving into place
        with ZipFile(tmp_zip) as zf:
            bad = zf.testzip()
            if bad is not None:
                raise ValueError(f"Corrupt ZIP member detected: {bad}")
            for rel, meta in manifest_files.items():
                with zf.open(meta["archive_member"]) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != meta["sha256"]:
                        raise ValueError(f"Checksum mismatch inside archive for {rel}")
        tmp_zip.replace(output_zip)

    manifest["compressed_bytes"] = output_zip.stat().st_size
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "Group11_eye_code.zip",
        help="Destination ZIP path (default: Group11_eye_code.zip in repository root).",
    )
    parser.add_argument(
        "--prefix",
        default="Group11_eye_code",
        help="Top-level directory name inside the ZIP archive.",
    )
    args = parser.parse_args()
    summary = build_zip(ROOT, args.output.resolve(), args.prefix)
    uncomp_mb = summary["uncompressed_bytes"] / (1024 * 1024)
    comp_mb = summary["compressed_bytes"] / (1024 * 1024)
    print(
        f"Wrote {args.output.resolve()} "
        f"({summary['file_count']} files, {uncomp_mb:.2f} MB uncompressed -> {comp_mb:.2f} MB zipped)"
    )


if __name__ == "__main__":
    main()
