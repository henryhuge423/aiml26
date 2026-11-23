"""Train and freeze the prescribed 20-epoch disc center/diameter regressor.

The only data loaded are prepared project-training photographs and targets.
No validation-selected checkpoint is produced: epoch 20 is always frozen.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pandas as pd
import torch
from training.data import sha256
from training.models import create_model
from training.engine import save_checkpoint, restore_checkpoint
from tools.audit_justraigs_disc_20261122 import write_json
from tools.prepare_disc_locator_20261122 import training_guard


def model():
    result=create_model('efficientnet_b0',ROOT/'models/checkpoints')
    result.classifier[1]=torch.nn.Linear(result.classifier[1].in_features,3)
    with torch.no_grad():
        result.classifier[1].bias.copy_(torch.tensor([.5,.5,math.log(.14)]))
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',default='configs/disc_quality_20261122/protocol.json')
    parser.add_argument('--smoke',action='store_true')
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    protocol=ROOT/args.config
    config=json.loads(protocol.read_text())
    settings=config['locator']
    run_root=ROOT/config['run_dir']
    assert sha256(protocol)==json.loads((run_root/'protocol-binding.json').read_text())['sha256']
    audit=json.loads((run_root/'locator-data-audit.json').read_text())
    assert audit['status']=='ready' and audit['protocol_sha256']==sha256(protocol)
    for path,digest in audit['outputs_sha256'].items():
        assert sha256(ROOT/path)==digest
    assert sha256(ROOT/config['manifest'])==config['manifest_sha256']
    full=pd.read_csv(ROOT/config['manifest'],keep_default_na=False)
    training_guard(full.loc[full.source.eq('chaksu') & full.split.eq('train')],full)
    prepared=ROOT/'data/prepared/disc_locator_20261122/train_manifest.csv'
    cache=torch.load(prepared.with_name('train320.pt'),map_location='cpu',weights_only=True)
    assert cache['protocol_sha256']==sha256(protocol) and cache['manifest_sha256']==sha256(prepared)
    rows=pd.read_csv(prepared,keep_default_na=False)
    assert rows.sample_id.to_list()==cache['sample_ids'] and len(rows)==517
    for row in rows.to_dict('records'):
        assert sha256(ROOT/'data'/row['path'])==row['sha256']
        assert sha256(ROOT/row['mask_path'])==row['mask_sha256']
    run=run_root/('locator_smoke' if args.smoke else 'locator')
    run.mkdir(parents=True,exist_ok=True)
    fingerprints=dict(protocol=sha256(protocol),dataset=sha256(prepared),cache=audit['outputs_sha256'][prepared.with_name('train320.pt').relative_to(ROOT).as_posix()],
                      implementation={p:sha256(ROOT/p) for p in ['tools/train_disc_locator_20261122.py','training/disc_quality.py','training/models.py','training/engine.py']})
    fingerprint=hashlib.sha256(json.dumps(fingerprints,sort_keys=True).encode()).hexdigest()
    checkpoint=run/'last.pt'
    if checkpoint.exists() and not args.resume:
        raise FileExistsError('existing checkpoint; use --resume or a new run')
    lock=run/'training.lock'
    try:
        lock_fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:
        raise RuntimeError('training lock already exists; inspect live process before resuming')
    os.write(lock_fd,str(os.getpid()).encode());os.close(lock_fd)
    started=time.time()
    state=dict(epoch=0,optimizer_updates=0,history=[],sample_draws=0)
    try:
        torch.set_num_threads(4)
        torch.manual_seed(settings['seed'])
        torch.cuda.manual_seed_all(settings['seed'])
        torch.backends.cudnn.benchmark=False
        torch.backends.cudnn.deterministic=True
        torch.backends.cuda.matmul.allow_tf32=False
        torch.backends.cudnn.allow_tf32=False
        device=torch.device('cuda')
        network=model().to(device)
        optimizer=torch.optim.AdamW(network.parameters(),lr=settings['learning_rate'],weight_decay=settings['weight_decay'])
        if args.resume:
            state=restore_checkpoint(checkpoint,network,optimizer,None,fingerprint,'cuda')
        images=cache['images'].permute(0,3,1,2).contiguous()
        targets=cache['targets']
        if args.smoke:
            images,targets=images[:16],targets[:16]
        mean=torch.tensor([.485,.456,.406],device=device)[None,:,None,None]
        std=torch.tensor([.229,.224,.225],device=device)[None,:,None,None]
        def normalized(indices):
            return (images[indices].to(device,dtype=torch.float32)/255-mean)/std
        epochs=1 if args.smoke else settings['epochs']
        write_json(run/'execution.json',dict(pid=os.getpid(),command=sys.argv,device=torch.cuda.get_device_name(),
                    torch_version=torch.__version__,started_at_utc=datetime.now(timezone.utc).isoformat(),
                    protocol_sha256=sha256(protocol),fingerprint=fingerprint,input_fingerprints=fingerprints,
                    epochs=epochs,batch_size=settings['batch_size'],microbatch_size=settings['microbatch_size'],amp=False,
                    batch_normalization='computed per microbatch of 8; gradients accumulated to effective batch 32',
                    training_images=len(images),role='project train',protected_test_inference=0))
        print(f'PID {os.getpid()}: CUDA training on {torch.cuda.get_device_name()}, {len(images)} training images',flush=True)
        initial=network.classifier[1].weight.detach().cpu().clone()
        for epoch in range(state['epoch'],epochs):
            network.train()
            indices=torch.randperm(len(images),generator=torch.Generator().manual_seed(settings['seed']+epoch))
            loss_sum=0.
            for batch_start in range(0,len(indices),settings['batch_size']):
                batch=indices[batch_start:batch_start+settings['batch_size']]
                optimizer.zero_grad(set_to_none=True)
                for start in range(0,len(batch),settings['microbatch_size']):
                    part=batch[start:start+settings['microbatch_size']]
                    prediction=network(normalized(part))
                    target=targets[part].to(device)
                    loss=torch.nn.functional.smooth_l1_loss(prediction,target,reduction='sum')/(len(batch)*3)
                    if not torch.isfinite(loss):
                        raise RuntimeError('nonfinite locator loss')
                    loss.backward()
                    loss_sum+=float(loss.detach())*len(batch)
                if not all(torch.isfinite(p.grad).all() for p in network.parameters() if p.grad is not None):
                    raise RuntimeError('nonfinite locator gradient')
                optimizer.step()
                state['optimizer_updates']+=1
                state['sample_draws']+=len(batch)
            epoch_loss=loss_sum/len(images)
            state['epoch']=epoch+1
            state['history'].append(dict(epoch=epoch+1,training_loss=epoch_loss,optimizer_updates=state['optimizer_updates'],elapsed_seconds=time.time()-started))
            save_checkpoint(checkpoint,network,optimizer,None,state,fingerprint)
            write_json(run/'status.json',dict(status='running',pid=os.getpid(),epoch=epoch+1,target_epochs=epochs,
                         optimizer_updates=state['optimizer_updates'],training_loss=epoch_loss,
                         sample_draws=state['sample_draws'],elapsed_seconds=time.time()-started,
                         checkpoint_sha256=sha256(checkpoint),protocol_sha256=sha256(protocol),protected_test_inference=0))
            print(f'Epoch {epoch+1}/{epochs}: loss={epoch_loss:.6f}, updates={state["optimizer_updates"]}, elapsed={time.time()-started:.1f}s',flush=True)
        if args.smoke:
            assert not torch.equal(initial,network.classifier[1].weight.detach().cpu())
        else:
            assert state['epoch']==20 and state['optimizer_updates']==20*math.ceil(517/32)
            assert state['sample_draws']==20*517
            final=run/'epoch20.pt'
            save_checkpoint(final,network,optimizer,None,state,fingerprint)
        summary=dict(status='complete',pid=os.getpid(),epochs_completed=state['epoch'],optimizer_updates=state['optimizer_updates'],
                     sample_draws=state['sample_draws'],training_images=len(images),training_role='project train',
                     history=state['history'],final_training_loss=state['history'][-1]['training_loss'],
                     selected_checkpoint='smoke last.pt' if args.smoke else 'fixed epoch20.pt; no validation selection',
                     checkpoint_sha256=sha256(checkpoint if args.smoke else final),protocol_sha256=sha256(protocol),
                     fingerprint=fingerprint,elapsed_seconds=time.time()-started,
                     geometric_acceptance='pending independent geometry evaluation',protected_test_inference=0)
        write_json(run/'run_summary.json',summary)
        write_json(run/'status.json',summary)
        print(json.dumps({k:summary[k] for k in ('status','epochs_completed','optimizer_updates','elapsed_seconds')},indent=2),flush=True)
    except Exception as exc:
        write_json(run/'status.json',dict(status='failed',pid=os.getpid(),error=f'{type(exc).__name__}: {exc}',
                   epoch=state['epoch'],optimizer_updates=state['optimizer_updates'],protected_test_inference=0))
        raise
    finally:
        lock.unlink(missing_ok=True)


if __name__=='__main__':
    main()
