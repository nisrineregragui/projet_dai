"""Seuil appris exclusivement sur la validation."""
import numpy as np

def select_threshold(truth, scores):
    options = []
    for t in sorted(set(float(p) for p in scores)):
        alarms = scores >= t
        tp = int(sum(alarms & (truth == 1)))
        fp = int(sum(alarms & (truth == 0)))
        fn = int(sum(~alarms & (truth == 1)))
        options.append(dict(threshold=t, precision=tp/max(1,tp+fp),
                            recall=tp/max(1,tp+fn), fp=fp, fn=fn, cost=10*fn+fp))
    feasible = [o for o in options if o['precision'] >= .80]
    if not feasible:
        raise ValueError("Aucun seuil avec précision ≥ 80 % sur validation")
    return min(feasible,key=lambda o:(o['cost'],o['fn'])),options

