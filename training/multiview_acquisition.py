"""Observed-history evidence fusion and marginal diagnostic acquisition value."""
from itertools import permutations
import numpy as np
import torch
from torch import nn


HISTORIES = [()] + [history for size in range(1, 4) for history in permutations(range(3), size)]
HISTORY_INDEX = {history: index for index, history in enumerate(HISTORIES)}
STATES = np.array([sum(1 << action for action in history) for history in HISTORIES])
CHILDREN = np.array([[HISTORY_INDEX.get(history + (action,), -1) if action not in history else -1
                      for action in range(3)] for history in HISTORIES])


def seen_states(history):
    states = [0]
    for action in history:
        states.append(states[-1] | (1 << action))
    return states


def observed_design(embedding, scores, quality_features, memory=True):
    """Read only the photographs observed along each acquisition history."""
    logit = np.log(np.clip(scores, 1e-5, 1-1e-5) / np.clip(1-scores, 1e-5, 1-1e-5))
    evidence = np.concatenate([embedding, logit[..., None]], axis=-1)
    inputs = []
    for history in HISTORIES:
        seen = seen_states(history)
        current = seen[-1]
        if not memory:
            seen = [current]
        logits = logit[:, seen]
        attempted = np.broadcast_to([(STATES[HISTORY_INDEX[history]] >> action) & 1 for action in range(3)],
                                    (len(scores), 3))
        inputs.append(np.concatenate([evidence[:, current], evidence[:, seen].mean(1),
            quality_features[:, current], quality_features[:, seen].mean(1),
            logits.min(1)[:, None], logits.max(1)[:, None], logits.std(1)[:, None],
            attempted, np.full((len(scores), 1), len(seen)), np.ones((len(scores), 1))], axis=-1))
    return np.stack(inputs, axis=1).astype(np.float32)


def auxiliary_design(embedding, scores, quality_dimensions=12):
    logit = np.log(np.clip(scores, 1e-5, 1-1e-5) / np.clip(1-scores, 1e-5, 1-1e-5))[:, None]
    evidence = np.concatenate([embedding, logit], axis=-1)
    return np.concatenate([evidence, evidence, np.zeros((len(scores), 2*quality_dimensions)),
        logit, logit, np.zeros((len(scores), 4)), np.ones((len(scores), 1)),
        np.zeros((len(scores), 1))], axis=-1).astype(np.float32)


def forget_memory(inputs, quality_dimensions=12):
    """Drop past views during fitting so the same head also supports current-only evidence."""
    result = np.array(inputs, copy=True)
    evidence = (result.shape[-1] - 2*quality_dimensions - 8)//2
    quality_start = 2*evidence
    summary_start = quality_start + 2*quality_dimensions
    result[..., evidence:2*evidence] = result[..., :evidence]
    result[..., quality_start+quality_dimensions:summary_start] = result[..., quality_start:quality_start+quality_dimensions]
    result[..., summary_start:summary_start+2] = result[..., evidence-1:evidence]
    result[..., summary_start+2] = 0
    result[..., -2] = 1
    return result


class EvidenceFusionNet(nn.Module):
    def __init__(self, inputs):
        super().__init__()
        self.network = nn.Sequential(nn.Linear(inputs, 128), nn.LayerNorm(128), nn.SiLU(),
            nn.Dropout(.15), nn.Linear(128, 64), nn.SiLU(), nn.Linear(64, 1))

    def forward(self, inputs):
        return self.network(inputs).squeeze(-1)


def predict_evidence(payload, inputs):
    shape = inputs.shape[:-1]
    flat = ((inputs.reshape(-1, inputs.shape[-1]) - payload['mean']) / payload['scale']).astype(np.float32)
    net = EvidenceFusionNet(flat.shape[1]).eval()
    predictions = []
    with torch.inference_mode():
        for state in payload['states']:
            net.load_state_dict(state)
            scores = []
            for start in range(0, len(flat), 4096):
                scores.append(net(torch.from_numpy(flat[start:start+4096])).sigmoid().numpy())
            predictions.append(np.concatenate(scores))
    return np.mean(predictions, axis=0).reshape(shape)


def marginal_targets(scores, labels):
    loss = (np.asarray(scores) - np.asarray(labels)[:, None])**2
    values = np.zeros((*scores.shape, 3), dtype=np.float32)
    for history in range(len(HISTORIES)):
        for action, child in enumerate(CHILDREN[history]):
            if child >= 0:
                values[:, history, action] = loss[:, history] - loss[:, child]
    return values


def allocate_history(values, budget, stop_nonpositive=False):
    """Reassess after every observed retake and retain its actual history."""
    values = np.asarray(values)
    images = len(values)
    if values.shape != (images, len(HISTORIES), 3) or not 0 <= budget <= 3*images:
        raise ValueError('invalid history values or capture budget')
    history = np.zeros(images, dtype=int)
    counts = np.zeros(images, dtype=int)
    steps = []
    for _ in range(budget):
        available = values[np.arange(images), history].copy()
        available[CHILDREN[history] < 0] = -np.inf
        flat = int(np.argmax(available))
        row, action = divmod(flat, 3)
        value = available[row, action]
        if not np.isfinite(value):
            raise ValueError('no available action')
        if stop_nonpositive and value <= 0:
            break
        steps.append((row, action, float(value)))
        history[row] = CHILDREN[history[row], action]
        counts[row] += 1
    return history, counts, steps
