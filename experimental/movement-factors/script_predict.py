"""Exploratory leave-one-script-combination-out check, separate from frozen prediction."""
from pathlib import Path
import sys
import numpy as np
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import predict
import script_results as scripts

MODELS = {
    "order": ("order",),
    "scripts": ("order","sites"),
    "scripts_match4": ("order","sites","match4"),
    "scripts_match6": ("order","sites","match6"),
    "scripts_both": ("order","sites","match4","match6"),
}


def evaluate(rows):
    valid = [r for r in rows if r["status"]=="completed"]
    y = np.array([int(r["position"]=="3") for r in valid])
    codes = np.array([r["sites"] for r in valid])
    sites = np.array([[1 if c=="M" else -1 for c in code] for code in codes])
    x = dict(settings=np.array([predict.settings(r) for r in valid]),
             order=np.array([[1 if r["arm"]=="A" else -1] for r in valid]),
             sites=sites, match4=sites[:,[0]]*sites[:,[1]], match6=sites[:,[0]]*sites[:,[2]])
    scores = []
    for model, terms in MODELS.items():
        design = predict.matrix(x,terms)
        logits = np.full(len(y), np.nan)
        for code in scripts.SITES:
            test = codes==code
            beta = predict.fit(design[~test],y[~test])
            logits[test] = np.einsum("ij,j->i",design[test],beta)
        if not np.all(np.isfinite(logits)):
            raise ValueError("Missing held-out predictions")
        losses = np.logaddexp(0,logits)-y*logits
        errors = (expit(logits)-y)**2
        for code in ("pooled", *scripts.SITES):
            mask = codes==code if code!="pooled" else np.ones(len(y),dtype=bool)
            scores.append(dict(model=model, held_out=code, n=int(mask.sum()),
                               log_loss=round(float(losses[mask].mean()),8),
                               brier=round(float(errors[mask].mean()),8)))
    scripts.stats.write("exploratory-script-scores",scores)


if __name__ == "__main__":
    rows = scripts.stats.verified(scripts.script_check)
    scripts.stats.OUT.mkdir(exist_ok=True, parents=True)
    evaluate(rows)
