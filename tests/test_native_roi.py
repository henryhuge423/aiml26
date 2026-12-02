import numpy as np
from PIL import Image
from training.native_roi import physical_box, matched_crops


def test_thumbnail_box_maps_to_original_with_integer_padding():
    assert physical_box((0,80,320,240),640,320)==(0.,0.,640.,320.)
    assert physical_box((0,0,320,320),641,320)==(0.,-160.,641.,481.)
    assert physical_box((0,0,320,320),643,320)==(0.,-162.,643.,481.)


def test_extra_detail_and_same_extent():
    yy,xx=np.mgrid[:640,:640]
    rgb=np.repeat((((xx+yy)%2)*255).astype(np.uint8)[...,None],3,axis=2)
    high,low,_,box=matched_crops(Image.fromarray(rgb),(80,80,240,240))
    assert box==(160.,160.,480.,480.)
    assert np.asarray(high).std()>np.asarray(low).std()+50


def test_no_extra_resolution_at_320():
    rng=np.random.default_rng(2)
    photo=Image.fromarray(rng.integers(0,256,(320,320,3),dtype=np.uint8))
    high,low,_,_=matched_crops(photo,(80,80,240,240))
    np.testing.assert_array_equal(np.asarray(high),np.asarray(low))
