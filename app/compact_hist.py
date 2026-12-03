"""Evaluate the frozen numerical histogram trees without a scikit-learn runtime."""
import numpy as np


class FrozenHistogram:
    def __init__(self, archive, name):
        self.nodes = archive[f"{name}_nodes"]
        self.roots = archive[f"{name}_roots"]
        self.baseline = archive[f"{name}_baseline"]

    def predict_raw(self, features):
        features = np.asarray(features, dtype=np.float64)
        indices = np.broadcast_to(self.roots, (len(features), len(self.roots))).copy()
        while True:
            nodes = self.nodes[indices]
            leaves = nodes["is_leaf"] != 0
            if leaves.all():
                values = nodes["value"].reshape(len(features), -1, self.baseline.size)
                return self.baseline + values.sum(axis=1)
            values = np.take_along_axis(features, nodes["feature"], axis=1)
            left = np.where(np.isnan(values), nodes["missing_left"] != 0, values <= nodes["threshold"])
            indices += np.where(leaves, 0, np.where(left, nodes["left_offset"], nodes["right_offset"]))


class FrozenDefectClassifier:
    def __init__(self, path, labels):
        with np.load(path, allow_pickle=False) as archive:
            self.model = FrozenHistogram(archive, "defects")
        self.classes_ = labels

    def predict_proba(self, features):
        values = self.model.predict_raw(features)
        weights = np.exp(values - values.max(axis=1, keepdims=True))
        return weights / weights.sum(axis=1, keepdims=True)
