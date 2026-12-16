"""Repeat the historical held-out prediction checks, flagging one-class training folds."""
from pathlib import Path
import sys
import numpy as np
from scipy.special import expit

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare as a
sys.path.insert(0,str(HERE.parent/"movement-factors"))
import script_predict as sp
import predict as pred


def evaluate(rows,panel,language):
    main=[r for r in rows if a.valid(r) and r.get("copy","main")=="main" and r.get("balanced","1")=="1"]
    y=np.array([int(r["position"]=="3") for r in main])
    if panel=="factors":
        family=np.array([r["family"] for r in main])
        raw=[pred.features(r) for r in main]
        data={k:np.array([r[k] for r in raw],dtype=float) for k in raw[0]}
        models=pred.MODELS
    else:
        family=np.array([r["sites"] for r in main])
        sites=np.array([[1 if ch=="M" else -1 for ch in code] for code in family])
        data=dict(settings=np.array([pred.settings(r) for r in main]),
                  order=np.array([[1 if r["arm"]=="A" else -1] for r in main]),
                  sites=sites,match4=sites[:,[0]]*sites[:,[1]],match6=sites[:,[0]]*sites[:,[2]])
        models=sp.MODELS
    results=[]
    for name,terms in models.items():
        x=pred.matrix(data,terms)
        logits=np.full(len(main),np.nan)
        for f in sorted(set(family)):
            test=family==f
            if len(set(y[~test]))!=2:
                continue
            beta=pred.fit(x[~test],y[~test])
            logits[test]=np.einsum("ij,j->i",x[test],beta)
        for f in ["pooled",*sorted(set(family))]:
            idx=np.ones(len(main),bool) if f=="pooled" else family==f
            ok=np.isfinite(logits[idx]).all()
            scores=logits[idx]
            truth=y[idx]
            results.append(dict(panel=panel,lang=language,model=name,held_out=f,n=int(idx.sum()),
                           positives=int(truth.sum()),status="fit" if ok else "one_class_training_fold",
                           log_loss=round(float(np.mean(np.logaddexp(0,scores)-truth*scores)),8) if ok else "",
                           brier=round(float(np.mean((expit(scores)-truth)**2)),8) if ok else ""))
    return results


if __name__=="__main__":
    results=[]
    for panel in ("factors","type"):
        for lang,d in a.both(panel,"choices").items():
            results+=evaluate(list(d.values()),panel,lang)
    a.save("held-out",results)
