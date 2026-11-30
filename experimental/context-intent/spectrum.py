"""Exact finite composition-order decomposition plus cross-repeat sensitivity."""
import csv
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import HERE,read


def walsh(a):
    out=np.array(a,dtype=float,copy=True)
    n=out.shape[0]
    assert n>0 and n&(n-1)==0
    h=1
    while h<n:
        blocks=out.reshape((-1,2,h)+out.shape[1:])
        x,y=blocks[:,0].copy(),blocks[:,1].copy()
        blocks[:,0],blocks[:,1]=x+y,x-y
        h*=2
    return out/n


def selftest():
    masks=np.arange(4096)
    additive=7+3*(masks&1)-2*((masks>>5)&1)
    c=walsh(additive)
    assert np.isclose(c[1],-1.5) and np.isclose(c[32],1)
    assert np.isclose(np.sum(c[1:]**2),np.var(additive))
    assert np.count_nonzero(abs(c[1:])>1e-12)==2
    xor=(masks&1)^((masks>>1)&1)
    c=walsh(xor)
    assert np.isclose(c[3],-.5) and np.count_nonzero(abs(c[1:])>1e-12)==1
    print('Walsh additive/XOR/Parseval checks passed')


def main():
    selftest()
    p=read(HERE/'protocol.json');seeds=p['seeds'];metrics=p['primary_metrics']
    cases=[c+'-'+i for c in p['contexts'] for i in p['intents']]
    a={c:np.full((4096,3,len(metrics)),np.nan) for c in cases}
    with (HERE/'results'/'slot-features.csv').open() as f:
        for r in csv.DictReader(f):
            if r['status']=='completed':a[r['case']][int(r['mask']),seeds.index(int(r['seed']))]=[float(r[m]) for m in metrics]
    orders=np.array([m.bit_count() for m in range(4096)])
    output=[];skipped=[]
    for case,v in a.items():
        for j,metric in enumerate(metrics):
            y=v[:,:,j]
            if not np.isfinite(y).all():
                skipped.append({'case':case,'measure':metric,'reason':'incomplete factorial surface'});continue
            coefficients=walsh(y);mean=coefficients.mean(axis=1)
            energy=mean**2
            variance=float(np.var(y.mean(axis=1)))
            assert np.isclose(energy[1:].sum(),variance,atol=1e-12)
            cross=(coefficients[:,0]*coefficients[:,1]+coefficients[:,0]*coefficients[:,2]+coefficients[:,1]*coefficients[:,2])/3
            for order in range(1,13):
                selected=orders==order
                value=float(energy[selected].sum())
                output.append({'case':case,'measure':metric,'order':order,'terms':int(selected.sum()),
                               'mean_surface_variance':variance,'mean_surface_energy':value,
                               'mean_surface_energy_share':value/variance if variance else None,
                               'cross_repeat_energy':float(cross[selected].sum()),
                               **{f'energy_s{s}':float((coefficients[selected,i]**2).sum()) for i,s in enumerate(seeds)}})
    with (HERE/'results'/'composition-spectrum.csv').open('w',newline='') as f:
        if output:
            w=csv.DictWriter(f,fieldnames=list(output[0]),lineterminator='\n');w.writeheader();w.writerows(output)
    (HERE/'results'/'composition-spectrum-status.json').write_text(json.dumps({'skipped':skipped,'rows':len(output)},indent=2)+'\n')
    print(json.dumps({'rows':len(output),'skipped':skipped}))


if __name__=='__main__':main()
