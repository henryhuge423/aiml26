"""Map a disc request from the available thumbnail to the original photograph."""
import numpy as np
from PIL import Image, ImageOps


def thumbnail(photo, size=320):
    side = max(photo.size)
    return ImageOps.pad(photo.convert('RGB'), (side, side), color=0).resize(
        (size, size), Image.Resampling.BILINEAR)


def physical_box(box, width, height, size=320):
    side = max(width, height)
    left, top = round((side-width)*.5), round((side-height)*.5)
    return tuple(float(v)*side/size-offset for v, offset in zip(box, (left, top, left, top)))


def matched_crops(photo, box, size=320):
    """Identical physical extent; only the available pixel resolution differs."""
    rgb = photo.convert('RGB')
    preview = thumbnail(rgb, size)
    native_box = physical_box(box, *rgb.size, size)
    high = rgb.transform((size, size), Image.Transform.EXTENT, native_box,
                         resample=Image.Resampling.BILINEAR)
    low = preview.transform((size, size), Image.Transform.EXTENT, tuple(map(float, box)),
                            resample=Image.Resampling.BILINEAR)
    return high, low, preview, native_box


def cheap_geometry(width, height, diameter, box, fallback):
    side = max(width, height)
    crop_side = box[2]-box[0]
    return np.asarray([np.log1p(width), np.log1p(height), np.log1p(diameter),
        np.log1p(diameter*side/320), np.log1p(crop_side*side/320),
        (box[0]+box[2])/640, (box[1]+box[3])/640, float(fallback)], dtype=np.float32)


def _resize_extent(photo, box, size):
    margin=int(np.ceil(max(0,-box[0],-box[1],box[2]-photo.width,box[3]-photo.height)))
    if margin:
        photo=ImageOps.expand(photo,border=margin,fill=0)
        box=tuple(value+margin for value in box)
    return photo.resize((size,size),Image.Resampling.BILINEAR,box=tuple(box))


def matched_antialiased_crops(photo,box,size=320):
    """Matched fractional extent, with the same antialiased PIL resampling rule."""
    rgb=photo.convert('RGB')
    side=max(rgb.size)
    padded=ImageOps.pad(rgb,(side,side),color=0)
    preview=padded.resize((size,size),Image.Resampling.BILINEAR)
    original_box=tuple(float(v)*side/size for v in box)
    high=_resize_extent(padded,original_box,size)
    low=_resize_extent(preview,tuple(map(float,box)),size)
    return high,low,preview,physical_box(box,*rgb.size,size)
