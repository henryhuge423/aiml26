"""Build one standalone Eye Sentinel application ZIP from the frozen robust workbench artifacts."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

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


def make_sample_photos(output):
    """Draw same-eye pairs that exercise distinct image-quality scenarios."""
    side = 640
    grid_y, grid_x = np.mgrid[:side, :side]
    distance = np.hypot(grid_x - 318, grid_y - 317)
    rng = np.random.default_rng(41)
    falloff = np.maximum(0, 1 - (distance / 330) ** 2)
    disc = np.exp(-((grid_x - 433) ** 2 + (grid_y - 303) ** 2) / (2 * 32 ** 2))
    texture = rng.normal(0, 1.5, (side, side))
    center = np.exp(-((grid_x - 275) ** 2 + (grid_y - 326) ** 2) / (2 * 55 ** 2))
    channels = (
        (105 + 92 * falloff + 99 * disc - 27 * center) + texture,
        (32 + 53 * falloff + 126 * disc - 17 * center) + texture,
        (20 + 29 * falloff + 66 * disc - 8 * center) + texture,
    )
    retina = Image.fromarray(np.uint8(np.clip(np.stack(channels, axis=-1), 0, 255)))
    drawing = ImageDraw.Draw(retina)
    travel = np.linspace(0, 1, 48)
    for angle in np.linspace(0, 2 * np.pi, 13, endpoint=False):
        length = rng.uniform(112, 349)
        perspective = angle + 0.3 * np.sin(travel * np.pi)
        x = 429 + np.cos(perspective) * travel * length
        y = 304 + np.sin(perspective) * travel * length
        path = list(zip(x, y))
        drawing.line(path, fill=(126, 48, 36), width=4, joint="curve")
        branch_x = x[21] + np.cos(angle + 0.4) * travel * (length / 2)
        branch_y = y[21] + np.sin(angle + 0.4) * travel * (length / 2)
        drawing.line(list(zip(branch_x, branch_y)), fill=(126, 48, 36), width=2)
    pixels = np.asarray(retina).copy()
    pixels[distance >= 302] = (13, 12, 12)
    retina = Image.fromarray(pixels).filter(ImageFilter.GaussianBlur(0.6))
    dimmed_eye = ImageOps.mirror(retina)
    framed_eye = retina.rotate(12, fillcolor=(13, 12, 12), resample=Image.Resampling.BICUBIC)
    obstructed_eye = framed_eye.copy()
    ImageDraw.Draw(obstructed_eye).polygon(
        [(327, 0), (639, 0), (639, 639), (500, 639), (405, 390)],
        fill=(13, 12, 12),
    )
    soft_eye = ImageOps.mirror(framed_eye)
    pairs = {
        "focus": (retina.filter(ImageFilter.GaussianBlur(4.6)), retina),
        "exposure": (ImageEnhance.Brightness(dimmed_eye).enhance(0.42), dimmed_eye),
        "framing": (obstructed_eye, framed_eye),
        "persistent": (
            soft_eye.filter(ImageFilter.GaussianBlur(7.0)),
            soft_eye.filter(ImageFilter.GaussianBlur(6.4)),
        ),
    }
    output.mkdir()
    for name, (first, retake) in pairs.items():
        first.save(output / f"{name}-first.jpg", quality=90)
        retake.save(output / f"{name}-retake.jpg", quality=90)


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
        shutil.copyfile(TEMPLATE / "landing.html", site / "landing.html")
        shutil.copyfile(TEMPLATE / "cases.css", site / "cases.css")
        make_sample_photos(site / "samples")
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
                "demo_images": "Synthetic illustrations generated during packaging",
            },
            source_root=bundle_root,
        )
    (output / "SHA256SUMS.txt").write_text(checksum + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
