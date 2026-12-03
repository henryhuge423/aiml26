"""Assemble offline demo archives from a verified CPython tarball and target wheels."""
import argparse
import copy
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from package_model_release import ROOT, file_hash

TEMPLATE = ROOT / "tools/demo_bundle"
BUILD = ROOT / ".build/eye-sentinel-slim"
RUNTIME_VERSION = "3.11.18+20261124"
RUNTIME_SOURCE = "https://github.com/astral-sh/python-build-standalone/releases/tag/20261124"

TARGETS = {
    "windows-x64": (
        "x86_64-pc-windows-msvc",
        "ae1f5a86e700982f23eefec97fd71622a5719b5b7b952c0a43bad94c63a47825",
        ("win_amd64",),
        "Start Demo.cmd",
    ),
    "macos-arm64": (
        "aarch64-apple-darwin",
        "e9840948169972436f80241773458cdb95923a639f652c01bdc3f1066e45f113",
        ("macosx_14_0_arm64",),
        "Start Demo.command",
    ),
    "linux-x64": (
        "x86_64-unknown-linux-gnu",
        "d873f435e58d396a18858d4f52a335f1abe8cea385cb9d411ec511f958249d54",
        ("linux_x86_64", "manylinux_2_28_x86_64", "manylinux_2_27_x86_64",
         "manylinux_2_24_x86_64", "manylinux_2_17_x86_64", "manylinux2014_x86_64",
         "manylinux2010_x86_64"),
        "start-demo.sh",
    ),
}


def install_wheels(wheels, tags, target):
    if not wheels:
        raise ValueError("The target wheel cache is empty.")
    platform = [value for tag in tags for value in ("--platform", tag)]
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-index",
         "--no-deps", "--no-compile", "--only-binary=:all:", "--implementation", "cp",
         "--python-version", "3.11", "--abi", "cp311", *platform, "--target", str(target),
         *(str(wheel) for wheel in wheels)],
        check=True,
    )


def keep_runtime_member(member):
    parts = [part.lower() for part in PurePosixPath(member.name).parts]
    if any(part in {"__pycache__", "ensurepip", "idlelib", "tkinter", "tcl", "pip"} for part in parts):
        return False
    name = parts[-1].removesuffix(".exe")
    return not (name.startswith(("pip-", "tcl86", "tk86", "_tkinter")) or name in {"pip", "pip3", "pip3.11"})


def copy_runtime_to_tar(runtime, output, prefix):
    # Preserve the Unix interpreter's relative links and executable permissions.
    with tarfile.open(runtime, "r|gz") as source:
        for member in source:
            original = PurePosixPath(member.name)
            if not original.parts or original.parts[0] != "python" or ".." in original.parts:
                raise ValueError(f"Unexpected runtime member: {member.name}")
            if not keep_runtime_member(member):
                continue
            entry = copy.copy(member)
            entry.name = f"{prefix}/{original}"
            if entry.islnk():
                entry.linkname = f"{prefix}/{entry.linkname}"
            entry.pax_headers = {key: value for key, value in member.pax_headers.items()
                                 if key not in ("path", "linkpath")}
            if member.isfile():
                with source.extractfile(member) as contents:
                    output.addfile(entry, contents)
            else:
                output.addfile(entry)


def make_archive(path, staged, runtime, platform, launcher, prefix):
    if platform == "windows-x64":
        with tarfile.open(runtime, "r:gz") as python:
            python.extractall(staged, members=(member for member in python if keep_runtime_member(member)),
                              filter="data")
        with ZipFile(path, "w", compression=ZIP_DEFLATED, compresslevel=3) as archive:
            for file in sorted(staged.rglob("*")):
                if file.is_file():
                    entry = ZipInfo.from_file(file, f"{prefix}/{file.relative_to(staged).as_posix()}")
                    entry.compress_type = ZIP_DEFLATED
                    with file.open("rb") as source, archive.open(entry, "w") as destination:
                        shutil.copyfileobj(source, destination, 1024 * 1024)
        with ZipFile(path) as archive:
            if archive.testzip() is not None:
                raise ValueError("The portable ZIP failed CRC validation.")
        return

    with tarfile.open(path, "w:gz", compresslevel=3, copybufsize=1024 * 1024) as archive:
        def permissions(entry):
            if entry.name == f"{prefix}/{launcher}":
                entry.mode = 0o755
            return entry
        archive.add(staged, arcname=prefix, filter=permissions)
        copy_runtime_to_tar(runtime, archive, prefix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=TARGETS)
    parser.add_argument("--app", type=Path, default=BUILD / "eye-sentinel-demo.zip")
    parser.add_argument("--cache", type=Path, default=BUILD / "cache")
    parser.add_argument("--output", type=Path, default=BUILD / "release")
    args = parser.parse_args()
    triple, digest, tags, launcher = TARGETS[args.platform]
    filename = f"cpython-{RUNTIME_VERSION}-{triple}-install_only_stripped.tar.gz"
    runtime = args.cache.resolve() / filename
    if file_hash(runtime) != digest:
        raise ValueError(f"CPython archive hash mismatch for {filename}")
    wheels = sorted((args.cache.resolve() / f"{args.platform}-wheels").glob("*.whl"))
    app = args.app.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    name = f"eye-sentinel-demo-{args.platform}"
    extension = ".zip" if args.platform == "windows-x64" else ".tar.gz"
    final = output / (name + extension)

    with tempfile.TemporaryDirectory(prefix=f"{args.platform}-", dir=output) as temporary:
        stage = Path(temporary) / "staging"
        with ZipFile(app) as bundle:
            bundle.extractall(stage)
        install_wheels(wheels, tags, stage / "vendor")
        if args.platform == "windows-x64":
            for plugin in (stage / "vendor/cv2").glob("opencv_videoio_ffmpeg*.dll"):
                plugin.unlink()
        shutil.copyfile(TEMPLATE / "PORTABLE.md", stage / "START-HERE.md")
        if args.platform != "windows-x64":
            shutil.copyfile(TEMPLATE / "portable.sh", stage / launcher)
        provenance = {
            "platform": args.platform,
            "base_application_sha256": file_hash(app),
            "runtime": {"filename": filename, "sha256": digest, "source": RUNTIME_SOURCE},
            "runtime_subset": "Python without pip, Tk, and precompiled caches; no Windows OpenCV video plugin",
            "wheels": {wheel.name: file_hash(wheel) for wheel in wheels},
        }
        (stage / "portable-manifest.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        artifact = Path(temporary) / final.name
        make_archive(artifact, stage, runtime, args.platform, launcher, name)
        artifact.replace(final)
    digest = file_hash(final)
    output.joinpath(final.name + ".sha256").write_text(f"{digest}  {final.name}\n", encoding="ascii")
    print(f"{final}: {final.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
