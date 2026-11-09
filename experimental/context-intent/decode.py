"""Prespecified exploratory cross-context intent decoding, without paid model calls."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score,confusion_matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import RUN,HERE
from measures import METRICS
from features import words


def main():
    with (RUN/'replies.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['status']=='completed']
    for r in rows:
        r['normalized']=' '.join(words(r['reply']))
        r['label']=int(r['intent']=='action')
        flip=int(hashlib.sha256(('context-intent-label-control'+r['mask']).encode()).hexdigest()[:8],16)%2
        r['control']=r['label']^flip
    result=[]
    for source,target in [('deadline','creative'),('creative','deadline')]:
        train0=[r for r in rows if r['context']==source]
        test=[r for r in rows if r['context']==target]
        forms={r['normalized'] for r in test}
        for filter_seen in [False,True]:
            train=[r for r in train0 if not filter_seen or r['normalized'] not in forms]
            for label in ['label','control']:
                record={'source':source,'target':target,'exclude_shared_wording':filter_seen,'labels':label,
                        'train_n':len(train),'test_n':len(test),
                        'removed_train_rows':len(train0)-len(train),'train_class_counts':dict(__import__('collections').Counter(r[label] for r in train)),
                        'test_class_counts':dict(__import__('collections').Counter(r[label] for r in test))}
                if not train or not test or len({r[label] for r in train})<2:
                    record['status']='insufficient_coverage'
                else:
                    vec=TfidfVectorizer(ngram_range=(1,2),min_df=5,sublinear_tf=True)
                    x=vec.fit_transform(r['normalized'] for r in train)
                    model=LogisticRegression(C=1,max_iter=1000,random_state=0)
                    model.fit(x,[r[label] for r in train])
                    pred=model.predict(vec.transform(r['normalized'] for r in test))
                    record.update(status='completed',balanced_accuracy=float(balanced_accuracy_score([r[label] for r in test],pred)),
                                  confusion=confusion_matrix([r[label] for r in test],pred,labels=[0,1]).tolist(),
                                  max_iterations_used=int(model.n_iter_.max()),vocabulary_size=len(vec.vocabulary_))
                result.append(record)
    (HERE/'results'/'decoding.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
