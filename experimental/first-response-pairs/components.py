"""Separate between-pair variation associated with single members from pair residuals."""
from pathlib import Path
import sys
from statistics import correlation, mean
sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


def split_rates(rates):
    total=sum(rates.values())
    sums={name:sum(v for edge,v in rates.items() if name in edge) for name in a.s.NAMES}
    fit={(i,j):(sums[i]+sums[j])/10-total/55 for i,j in a.PAIRS}
    residual={edge:rates[edge]-fit[edge] for edge in a.PAIRS}
    for name in a.s.NAMES:
        if abs(sum(v for edge,v in residual.items() if name in edge))>1e-8:
            raise ValueError('Non-orthogonal fit')
    for edge in a.PAIRS:
        if abs(residual[edge]*11/9-a.residual(rates,edge))>1e-8:
            raise ValueError('Contrast mismatch')
    def energy(values):
        center=mean(values.values())
        return sum((x-center)**2 for x in values.values())
    total_ss=energy(rates)
    if abs(total_ss-energy(fit)-energy(residual))>1e-7:
        raise ValueError('Variance decomposition')
    return dict(raw=rates,fit=fit,error=residual,share=energy(fit)/total_ss if total_ss>1e-9 else '')


def compare(x,y,key):
    u,v=([part[key][k] for k in a.PAIRS] for part in (x,y))
    if min(max(u)-min(u),max(v)-min(v))<1e-9:
        return ''
    return correlation(u,v)


def decomposition(grid):
    full,groups=a.panels(grid)
    half={key+(seed,):a.cells([g for k,g in group if k[4]==seed])
          for key,group in groups.items() for seed in a.s.SEEDS[key[0]]}
    for language in ('all','ja','en'):
        for role in a.ROLES:
            summary={}
            for split in a.SPLITS:
                for seed in [None]+a.s.SEEDS[split]:
                    rows=[stats for (f,c,l),stats in full.items() if f==split and language in ('all',l)]
                    if seed:
                        rows=[stats for (f,c,l,i),stats in half.items()
                              if i==seed and f==split and language in ('all',l)]
                    rates={e:mean(row[e,role]['pair'] for row in rows) for e in a.PAIRS}
                    summary[split,seed]=split_rates(rates)
            first,last=a.SPLITS
            x,y=summary[first,None],summary[last,None]
            r=dict(language=language,role=role,edges=66,discover_share=x['share'],transfer_share=y['share'])
            for col in ('raw','fit','error'):
                r[col+'_r']=compare(x,y,col)
                for split in a.SPLITS:
                    one,two=(summary[split,i] for i in a.s.SEEDS[split])
                    r[split+'_'+col+'_seed_r']=compare(one,two,col)
            yield r


if __name__=='__main__':
    text=a.render(list(decomposition(a.load())))
    dest=a.OUT/'components.csv'
    if sys.argv[1:]==['--write']:
        dest.write_text(text)
    elif sys.argv[1:]!=['--check'] or dest.read_text()!=text:
        raise SystemExit('Specify --write or --check')
    print(text)
