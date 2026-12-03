"""Equal-size optic-disc/control regions and equal-dose local defocus."""
import math
import cv2
import numpy as np
from PIL import Image, ImageOps


def foreground(image):
    active=(image.max(axis=2)>8).astype(np.uint8)
    count,labels,stats,_=cv2.connectedComponentsWithStats(active,8)
    if count<=1:return active.astype(bool)
    biggest=1+np.argmax(stats[1:,cv2.CC_STAT_AREA])
    padded = np.pad((labels == biggest).astype(np.uint8), 1)
    cv2.floodFill(padded, None, (0, 0), 2, flags=4)
    return padded[1:-1, 1:-1] != 2


def square(center,side):
    cx,cy=np.rint(center).astype(int)
    x,y=cx-side//2,cy-side//2
    return int(x),int(y),int(x+side),int(y+side)


def inside(box,width,height):
    return box[0]>=0 and box[1]>=0 and box[2]<=width and box[3]<=height


def overlap(a,b):
    return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])


def statistics(rgb,mask=None):
    rgb=np.asarray(rgb).astype(np.float32)/255
    active=(rgb.max(2)>8/255) if mask is None else np.asarray(mask,dtype=bool)
    active=cv2.erode(active.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
    if not active.any():return dict(mean_luminance=np.nan,green_contrast_std=np.nan,log_laplacian_variance=np.nan)
    green=rgb[...,1]
    luminance=.2126*rgb[...,0]+.7152*green+.0722*rgb[...,2]
    return dict(mean_luminance=float(luminance[active].mean()),green_contrast_std=float(green[active].std()),
                log_laplacian_variance=math.log(max(float(cv2.Laplacian(green,cv2.CV_32F)[active].var()),1e-12)))


def resized_statistics(rgb,box,mask):
    x1,y1,x2,y2=box
    crop=Image.fromarray(rgb[y1:y2,x1:x2]).resize((128,128),Image.Resampling.BILINEAR)
    active=Image.fromarray(mask[y1:y2,x1:x2].astype(np.uint8)*255).resize((128,128),Image.Resampling.NEAREST)
    return statistics(np.asarray(crop),np.asarray(active)>0)


def measure_regions(image_rgb,location):
    height,width=image_rgb.shape[:2]
    padded=ImageOps.pad(Image.fromarray(image_rgb),(max(width,height),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR)
    values={f'whole_{k}':v for k,v in statistics(np.asarray(padded)).items()}
    for region in ('disc','off_disc'):
        values.update({f'{region}_{key}':np.nan for key in ('mean_luminance','green_contrast_std','log_laplacian_variance')})
    values.update(region_status='localization_failed',disc_box=None,off_disc_box=None,
                  disc_foreground_coverage=np.nan,off_disc_foreground_coverage=np.nan)
    if location.status!='ok':return values
    active=foreground(image_rgb)
    if not active.any():values['region_status']='empty_field';return values
    diameter=location.diameter_px;side=int(round(2*diameter))
    if side<2:values['region_status']='empty_crop';return values
    disc_box=square(location.center_xy,side)
    values['disc_box']=disc_box
    if not inside(disc_box,width,height):values['region_status']='disc_crop_out_of_bounds';return values
    x1,y1,x2,y2=disc_box
    coverage=float(active[y1:y2,x1:x2].mean());values['disc_foreground_coverage']=coverage
    if coverage<.9:values['region_status']='disc_insufficient_foreground';return values
    values.update({f'disc_{k}':v for k,v in resized_statistics(image_rgb,disc_box,active).items()})
    ys,xs=np.where(active);field_center=np.array([xs.mean(),ys.mean()])
    disc_center=np.rint(location.center_xy)
    radial_distance=np.linalg.norm(disc_center-field_center)
    candidates=[]
    for offset in (2.25,3):
        for angle in range(0,360,45):
            center=np.rint(disc_center+offset*diameter*np.array([math.cos(math.radians(angle)),math.sin(math.radians(angle))]))
            box=square(center,side)
            if not inside(box,width,height) or overlap(box,disc_box):continue
            x1,y1,x2,y2=box;fraction=float(active[y1:y2,x1:x2].mean())
            if fraction<.9:continue
            candidates.append((abs(np.linalg.norm(center-field_center)-radial_distance),offset,angle,box,fraction,center))
    if not candidates:values['region_status']='missing_control';return values
    _,offset,angle,box,fraction,center=min(candidates,key=lambda x:x[:3])
    values.update(region_status='ok',off_disc_box=box,off_disc_foreground_coverage=fraction,
                  off_disc_center_x=float(center[0]),off_disc_center_y=float(center[1]),control_offset_diameters=offset,control_angle_degrees=angle)
    values.update({f'off_disc_{k}':v for k,v in resized_statistics(image_rgb,box,active).items()})
    return values


def defocus_mask(shape,center,radius):
    """Translate one integer-centered discrete mask; taper stays inside radius."""
    height,width=shape[:2];cx,cy=np.rint(center).astype(int)
    ys,xs=np.ogrid[:height,:width]
    distance=np.sqrt((xs-cx)**2+(ys-cy)**2)
    inner=.85*radius
    mask=np.where(distance<=inner,1.,np.where(distance<radius,.5*(1+np.cos(np.pi*(distance-inner)/(.15*radius))),0.))
    return mask.astype(np.float32)


def apply_local_defocus(image_320,center_xy,radius_px,sigma_px):
    if sigma_px==0:return image_320.copy()
    mask=defocus_mask(image_320.shape,center_xy,radius_px)
    blurred=cv2.GaussianBlur(image_320,(0,0),sigmaX=sigma_px,sigmaY=sigma_px,borderType=cv2.BORDER_REFLECT_101)
    result=np.rint(image_320.astype(np.float32)*(1-mask[...,None])+blurred.astype(np.float32)*mask[...,None]).clip(0,255).astype(np.uint8)
    return result


def stress_pair_eligible(image_320,disc_center,control_center,radius):
    if control_center is None:return False,'missing_control'
    active=foreground(image_320)
    masks=[defocus_mask(image_320.shape,center,radius) for center in (disc_center,control_center)]
    for center,mask in zip((disc_center,control_center),masks):
        cx,cy=np.rint(center)
        if cx-radius<0 or cy-radius<0 or cx+radius>=image_320.shape[1] or cy+radius>=image_320.shape[0]:
            return False,'mask_out_of_bounds'
        if not active[mask>0].all():return False,'mask_outside_field'
    if not np.isclose(masks[0].sum(dtype=np.float64),masks[1].sum(dtype=np.float64),rtol=0,atol=1e-8):return False,'unequal_mask_mass'
    if ((masks[0]>0)&(masks[1]>0)).any():return False,'overlapping_masks'
    return True,'ok'
