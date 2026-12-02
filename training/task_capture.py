"""Task-directed acquisition on a graph of observed capture states."""
import numpy as np

from .active_capture import ACTIONS, simulate_capture


def corrected_parameters(parameters, mask):
    p = dict(parameters)
    for index, action in enumerate(ACTIONS):
        if mask & (1 << index):
            p[{'refocus': 'sigma', 'exposure': 'exposure', 'obstruction': 'opacity'}[action]] = 1. if action == 'exposure' else 0.
    return p


def capture_states(reference, parameters):
    """Eight cumulative action states, including the original degraded capture."""
    return np.stack([simulate_capture(reference, corrected_parameters(parameters, mask)) for mask in range(8)])


def task_loss(scores, labels, threshold, objective):
    scores = np.asarray(scores)
    labels = np.asarray(labels)
    if objective == 'brier':
        return (scores - labels) ** 2
    if objective == 'error':
        return ((scores > threshold) != labels).astype(float)
    raise ValueError(objective)


def action_targets(scores, labels, threshold, objective):
    losses = task_loss(scores, np.asarray(labels)[:, None], threshold, objective)
    targets = np.empty((*scores.shape, 3))
    for state in range(8):
        for action in range(3):
            targets[:, state, action] = losses[:, state] - losses[:, state | (1 << action)]
    return targets


def allocate(values, budget, sequential=False):
    """Greedy allocation from current observations; no future pixels or labels."""
    values = np.asarray(values)
    n = len(values)
    if values.shape != (n, 8, 3) or not 0 <= budget <= (3 if sequential else 1) * n:
        raise ValueError('invalid values or capture budget')
    states = np.zeros(n, dtype=int)
    counts = np.zeros(n, dtype=int)
    steps = []
    for _ in range(budget):
        scores = values[np.arange(n), states].copy()
        for action in range(3):
            scores[(states & (1 << action)) != 0, action] = -np.inf
        if not sequential:
            scores[counts > 0] = -np.inf
        flat = int(np.argmax(scores))
        row, action = divmod(flat, 3)
        if not np.isfinite(scores[row, action]):
            raise ValueError('no available acquisition action')
        steps.append((row, action, float(scores[row, action])))
        states[row] |= 1 << action
        counts[row] += 1
    return states, counts, steps


def outcome(scores, labels, quality, states, threshold):
    p = scores[np.arange(len(scores)), states]
    y = np.asarray(labels)
    calls = p > threshold
    return dict(fn=int(((y == 1) & ~calls).sum()), fp=int(((y == 0) & calls).sum()),
                errors=int((calls != y).sum()), brier=float(np.mean((p-y)**2)),
                mean_detail=float(np.mean(quality[np.arange(len(scores)), states])))
