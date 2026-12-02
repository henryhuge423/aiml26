"""Train local segmentation and injected-defect classifiers without disease-test access."""
import hashlib
import json
import shutil
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import cv2
import joblib
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch
from torch.nn import functional as F
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from training.data import sha256
from training.models import INITIALIZATIONS
from training.disc_segmenter import DiscSegmenter, SegmentedDiscLocator
from training.disc_quality import location_from_mask
from training.disc_regions import square, inside
from training.capture_quality import crop_features, FEATURE_NAMES
from tools.measure_disc_quality_20261122 import summarize_geometry


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    config_path = ROOT/'configs/capture_20261201/protocol.json'
    config = json.loads(config_path.read_text())
    out = ROOT/config['run_dir']
    out.mkdir(parents=True, exist_ok=True)
    if (out/'segmentation/best.pt').exists():
        raise FileExistsError('Use a new run directory for a new training experiment')
    torch.set_num_threads(4)
    torch.manual_seed(config['seed'])
    np.random.seed(config['seed'])
    torch.backends.cudnn.deterministic = True
    rows = pd.read_csv(ROOT/config['train_manifest'], keep_default_na=False)
    assert len(rows) == 517 and set(rows.split) == {'train'}
    groups = sorted(rows.related_group.unique(), key=lambda x: hashlib.sha256(
        (str(config['seed'])+x).encode()).hexdigest())
    held = set(groups[:round(.2*len(groups))])
    rows['capture_role'] = np.where(rows.related_group.isin(held), 'validation', 'train')
    assert rows.groupby('related_group').capture_role.nunique().max() == 1
    rows.to_csv(out/'training-split.csv', index=False)
    write(out/'protocol-binding.json', {'protocol_sha256': sha256(config_path),
        'training_manifest_sha256': sha256(ROOT/config['train_manifest']),
        'split_sha256': sha256(out/'training-split.csv'),
        'implementation_sha256': {p: sha256(ROOT/p) for p in [
            'training/disc_segmenter.py', 'training/capture_quality.py', 'tools/train_capture_models_20261201.py']}})
    for relative in ['training/disc_segmenter.py','training/capture_quality.py','tools/train_capture_models_20261201.py']:
        destination = out/'training-sources'/relative
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/relative,destination)
    images, masks, crops = [], [], []
    size = config['image_size']
    for row in rows.itertuples():
        path, maskpath = ROOT/'data'/row.path, ROOT/row.mask_path
        assert sha256(path) == row.sha256 and sha256(maskpath) == row.mask_sha256
        with Image.open(path) as im, Image.open(maskpath) as mask:
            im, mask = im.convert('RGB'), mask.convert('L')
            side = max(im.size)
            images.append(np.asarray(ImageOps.pad(im, (side, side), color=0).resize((size, size))))
            masks.append(np.asarray(ImageOps.pad(mask, (side, side), color=0).resize(
                (size, size), Image.Resampling.NEAREST)) > 0)
            location = location_from_mask(np.asarray(mask) > 0)
            box = square(location.center_xy, round(2*location.diameter_px))
            crops.append(np.asarray(im.crop(box).resize((128, 128))))
    train = np.flatnonzero(rows.capture_role.eq('train'))
    val = np.flatnonzero(rows.capture_role.eq('validation'))
    xs = torch.from_numpy(np.stack(images)).permute(0, 3, 1, 2)
    ys = torch.from_numpy(np.stack(masks))[:, None].float()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    network = DiscSegmenter().to(device)
    name, digest = INITIALIZATIONS['efficientnet_b0']
    initpath = ROOT/'models/checkpoints'/name
    assert sha256(initpath) == digest
    initial = torch.load(initpath, map_location='cpu', weights_only=True)
    network.encoder.load_state_dict({k.removeprefix('features.'):v for k,v in initial.items() if k.startswith('features.')})
    optimizer = torch.optim.AdamW(network.parameters(), lr=config['learning_rate'], weight_decay=1e-4)
    mean = torch.tensor([.485,.456,.406], device=device)[None,:,None,None]
    std = torch.tensor([.229,.224,.225], device=device)[None,:,None,None]
    history, best, start, updates = [], -1., time.time(), 0
    (out/'segmentation').mkdir(exist_ok=True)
    print(f'Training segmentation: {len(train)} train, {len(val)} validation images on {device}', flush=True)
    for epoch in range(config['epochs']):
        network.train()
        loss_sum = 0.
        for indices in np.array_split(np.random.permutation(train), int(np.ceil(len(train)/config['batch_size']))):
            x = xs[indices].to(device).float()/255
            y = ys[indices].to(device)
            theta = torch.zeros((len(indices),2,3), device=device)
            theta[:,0,0] = torch.where(torch.rand(len(indices),device=device)>.5, 1., -1.)
            theta[:,1,1] = torch.where(torch.rand(len(indices),device=device)>.5, 1., -1.)
            scale = .9+.2*torch.rand(len(indices),device=device)
            theta[:,:, :2] *= scale[:,None,None]
            theta[:,:,2] = .12*(torch.rand(len(indices),2,device=device)-.5)
            grid = F.affine_grid(theta,x.shape,align_corners=False)
            x = F.grid_sample(x,grid,align_corners=False)
            y = F.grid_sample(y,grid,mode='nearest',align_corners=False)
            x = (x*(.8+.4*torch.rand(len(indices),1,1,1,device=device))).clamp(0,1)
            logits = network((x-mean)/std)
            p = logits.sigmoid()
            dice = (2*(p*y).sum((1,2,3))+1)/(p.sum((1,2,3))+y.sum((1,2,3))+1)
            loss = F.binary_cross_entropy_with_logits(logits,y,pos_weight=torch.tensor(8.,device=device)) + (1-dice).mean()
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(network.parameters(),5.)
            optimizer.step()
            updates += 1
            loss_sum += float(loss.detach())*len(indices)
        network.eval()
        scores = []
        with torch.inference_mode():
            for indices in np.array_split(val,int(np.ceil(len(val)/8))):
                p = network((xs[indices].to(device).float()/255-mean)/std).sigmoid()
                y = ys[indices].to(device)
                scores.extend(((2*(p*y).sum((1,2,3))+1)/(p.sum((1,2,3))+y.sum((1,2,3))+1)).cpu().tolist())
        metric = float(np.mean(scores))
        history.append(dict(epoch=epoch+1,training_loss=loss_sum/len(train),validation_soft_dice=metric,
                            optimizer_updates=updates,elapsed_seconds=time.time()-start))
        payload = dict(model=network.state_dict(),epoch=epoch+1,image_size=size,validation_soft_dice=metric)
        torch.save(payload,out/'segmentation/last.pt')
        if metric > best:
            best = metric
            torch.save(payload,out/'segmentation/best.pt')
        write(out/'segmentation/status.json',dict(status='running',history=history))
        print(f'Epoch {epoch+1}/{config["epochs"]}: loss={loss_sum/len(train):.4f}, val Dice={metric:.4f}',flush=True)
    selected = torch.load(out/'segmentation/best.pt',map_location='cpu',weights_only=True)
    write(out/'segmentation/run_summary.json',dict(status='complete',train_images=len(train),validation_images=len(val),
        train_groups=len(set(rows.iloc[train].related_group)),validation_groups=len(held),epochs=config['epochs'],
        selected_epoch=selected['epoch'],selected_validation_soft_dice=best,final_validation_soft_dice=history[-1]['validation_soft_dice'],
        optimizer_updates=updates,history=history,checkpoint_sha256=sha256(out/'segmentation/best.pt'),protected_disease_test_inference=0))
    write(out/'segmentation/status.json',dict(status='complete',selected_epoch=selected['epoch'],epochs=config['epochs']))
    # Original crops only serve as controls for added corruption, not gradability labels.
    features, labels, base_indices = [], [], []
    for i, crop in enumerate(crops):
        rng = np.random.default_rng(config['seed']+i)
        defects = {'original':crop, 'defocus':cv2.GaussianBlur(crop,(0,0),float(rng.uniform(1.5,4))),
                   'dark':np.rint(crop*rng.uniform(.15,.4)).astype(np.uint8),
                   'bright':np.clip(crop.astype(float)*rng.uniform(2,3.5)+30,0,255).astype(np.uint8)}
        blocked = crop.copy()
        blocked[35:75,:] = 0
        defects['obstruction'] = blocked
        for label, image in defects.items():
            features.append(crop_features(image)); labels.append(label); base_indices.append(i)
    data = np.asarray(features)
    labels = np.asarray(labels)
    fit = np.isin(base_indices,train)
    classifier = HistGradientBoostingClassifier(max_iter=150,max_leaf_nodes=15,l2_regularization=2,random_state=config['seed'])
    classifier.fit(data[fit],labels[fit])
    predictions = classifier.predict(data[~fit])
    joblib.dump(classifier,out/'defect_classifier.joblib')
    write(out/'defect-summary.json',dict(label_definition=config['quality_labels'],feature_names=FEATURE_NAMES,
        train_crops=int(fit.sum()),validation_crops=int((~fit).sum()),classes=classifier.classes_.tolist(),
        balanced_accuracy=balanced_accuracy_score(labels[~fit],predictions),
        confusion_matrix=confusion_matrix(labels[~fit],predictions,labels=classifier.classes_).tolist(),
        checkpoint_sha256=sha256(out/'defect_classifier.joblib'),group_overlap=0,clinical_cause_validation=False))
    print('Injected-defect classifier trained; evaluating repeated geometry development set',flush=True)
    locator = SegmentedDiscLocator(out/'segmentation/best.pt',str(device))
    geometry = pd.read_csv(ROOT/config['geometry_manifest'],keep_default_na=False)
    geometry = geometry[geometry.association_status.eq('eligible_after_image_audit')]
    results = []
    for row in geometry.itertuples():
        assert sha256(ROOT/row.path)==row.sha256 and sha256(ROOT/row.mask_path)==row.mask_sha256
        with Image.open(ROOT/row.path) as im, Image.open(ROOT/row.mask_path) as mask:
            rgb = np.asarray(im.convert('RGB'))
            expert = location_from_mask(np.asarray(mask)>0)
        predicted = locator.locate_disc(rgb)
        box = square(predicted.center_xy,round(2*predicted.diameter_px)) if predicted.status=='ok' else (0,0,0,0)
        x1,y1,x2,y2 = box
        coverage = float(expert.mask[max(0,y1):min(row.height,y2),max(0,x1):min(row.width,x2)].sum()/expert.mask.sum())
        results.append(dict(sample_id=row.sample_id,camera=row.camera,localization_status=predicted.status,
            crop_in_bounds=predicted.status=='ok' and inside(box,row.width,row.height),expert_coverage=coverage,
            normalized_center_error=float(np.linalg.norm(np.array(predicted.center_xy)-expert.center_xy)/expert.diameter_px) if predicted.status=='ok' else None))
    pd.DataFrame(results).to_csv(out/'geometry-rows.csv',index=False)
    total = summarize_geometry(results)
    write(out/'geometry-summary.json',dict(overall=total,per_camera={c:summarize_geometry([r for r in results if r['camera']==c]) for c in sorted(geometry.camera.unique())},
        accepted=total['coverage_fraction']>=.9 and total['localized_fraction']>=.9 and total['normalized_center_error_p90'] is not None and total['normalized_center_error_p90']<=.5,
        role=config['geometry_role'],checkpoint_sha256=sha256(out/'segmentation/best.pt'),protected_disease_test_inference=0))
    print(json.dumps(total,indent=2),flush=True)


if __name__=='__main__':
    main()
