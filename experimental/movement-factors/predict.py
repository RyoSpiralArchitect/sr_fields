"""Out-of-family binary prediction. Each held-out wording family is scored once per model."""
from pathlib import Path
import sys
import numpy as np
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize as stats

MODELS = {
    "settings": (),
    "order": ("order",),
    "meaning": ("order","stop"),
    "length": ("order","length"),
    "overlap": ("order","overlap"),
    "three": ("order","stop","length","overlap"),
    "full": ("order","stop","length","overlap","style","verbs"),
}


def settings(r):
    t = float(r["temperature"])
    return [1, 1 if r["policy"]=="all" else -1, 1 if t>=.8 else -1,
            1 if t in (.4,1.2) else -1, 1 if t in (0,1.2) else -1]


def features(r):
    # +/-1 contrasts. The two style contrasts span three levels.
    arm = 1 if r["arm"]=="A" else -1
    return {
        "settings": settings(r),
        "order": [arm],
        "stop": [1 if r["meaning"]=="stop" else -1],
        "length": [(int(r["chars"])-11)/2],
        "overlap": [2*int(r["overlap"])-1],
        "style": {"compact":[-1,-1], "kana":[1,0], "there":[0,1]}[r["style"]],
        "verbs": [2*int(r[k])-1 for k in ("verb","other")],
    }


def matrix(data, terms):
    columns = [data["settings"]]
    for term in terms:
        columns.append(data[term])
        if term != "order":
            columns.append(data[term]*data["order"])
    return np.column_stack(columns)


def fit(x, y):
    penalty = np.eye(x.shape[1])
    penalty[0,0] = 0
    beta = np.zeros(x.shape[1])
    for _ in range(60):
        p = expit(np.einsum("ij,j->i", x, beta))
        grad = np.einsum("ij,i->j", x, p-y) + penalty.diagonal()*beta
        hess = np.einsum("ij,ik,i->jk", x, x, p*(1-p)) + penalty
        step = np.linalg.solve(hess, grad)
        beta -= step
        if np.max(np.abs(step)) < 1e-9:
            return beta
    raise ValueError("Ridge logistic fit did not converge")


def evaluate(rows):
    main = [r for r in rows if r["copy"]=="main" and r["balanced"]=="1" and r["status"]=="completed"]
    family = np.array([r["family"] for r in main])
    y = np.array([int(r["position"]=="3") for r in main])
    raw = [features(r) for r in main]
    data = {k:np.array([r[k] for r in raw], dtype=float) for k in raw[0]}
    all_scores, predictions, calibration = [], {}, []
    for model, terms in MODELS.items():
        x = matrix(data, terms)
        logit = np.full(len(y), np.nan)
        for label in stats.f.FORMS:
            test = family == label
            beta = fit(x[~test],y[~test])
            logit[test] = np.einsum("ij,j->i", x[test], beta)
        if not np.all(np.isfinite(logit)):
            raise ValueError("Invalid held-out prediction")
        predictions[model] = expit(logit)
        losses = np.logaddexp(0, logit) - y*logit
        errors = (predictions[model]-y)**2
        for label in ("pooled", *stats.f.FORMS):
            mask = family==label if label!="pooled" else np.ones(len(y),dtype=bool)
            all_scores.append(dict(model=model, test_family=label, n=int(mask.sum()),
                                   log_loss=round(float(losses[mask].mean()),8),
                                   brier=round(float(errors[mask].mean()),8)))
            a = mask & (data["order"][:,0]==1)
            b = mask & (data["order"][:,0]==-1)
            calibration.append(dict(model=model, test_family=label, valid_A=int(a.sum()), valid_B=int(b.sum()),
                                    observed_pp=round(float(100*(y[a].mean()-y[b].mean())),5),
                                    predicted_pp=round(float(100*(predictions[model][a].mean()-
                                                                  predictions[model][b].mean())),5)))
    stats.write("held-out-scores", all_scores)
    stats.write("held-out-order-gaps", calibration)
    for row in sorted(all_scores,key=lambda r:r["log_loss"]):
        if row["test_family"]=="pooled":
            print(row["model"],row["log_loss"],row["brier"])


if __name__ == "__main__":
    rows = stats.verified()
    stats.OUT.mkdir(exist_ok=True)
    evaluate(rows)
