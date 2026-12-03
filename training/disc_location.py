"""Recover optic-disc geometry from original-space and model-space masks."""
from dataclasses import dataclass
import math

import cv2
import numpy as np
from PIL import Image


@dataclass
class DiscLocation:
    center_xy: tuple[float, float]
    diameter_px: float
    mask: np.ndarray
    status: str


def location_from_mask(mask):
    if mask.ndim != 2:
        raise ValueError("mask must be two dimensional")
    ys, xs = np.where(mask)
    if not len(xs):
        return DiscLocation((math.nan, math.nan), math.nan, mask.astype(bool), "empty_mask")
    center = float(xs.mean()), float(ys.mean())
    diameter = 2 * math.sqrt(len(xs) / math.pi)
    touches_border = xs.min() == 0 or ys.min() == 0 or xs.max() == mask.shape[1] - 1 or ys.max() == mask.shape[0] - 1
    return DiscLocation(center, diameter, mask.astype(bool), "mask_touches_border" if touches_border else "ok")


def location_from_segmentation(mask, width, height):
    side = max(width, height)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    if count > 1:
        mask = (labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    square = np.asarray(Image.fromarray(mask * 255).resize((side, side), Image.Resampling.NEAREST)) > 0
    left, top = (side - width) // 2, (side - height) // 2
    location = location_from_mask(square[top:top + height, left:left + width])
    if location.status == "ok" and not 0.001 < mask.mean() < 0.12:
        location.status = "implausible_disc_area"
    return location
