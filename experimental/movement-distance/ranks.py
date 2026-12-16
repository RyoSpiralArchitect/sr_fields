"""Spearman correlation and exact tests permuting names, never independent edges."""
from functools import lru_cache
from itertools import permutations,combinations
from math import sqrt
from operator import itemgetter


def ranks(values):
    # Double the centered midranks, so all permutation comparisons are exact.
    order=sorted(range(len(values)),key=values.__getitem__)
    out=[0]*len(order)
    i=0
    while i<len(order):
        j=i+1
        while j<len(order) and values[order[j]]==values[order[i]]:
            j+=1
        for k in order[i:j]:
            out[k]=i+j-len(order)
        i=j
    return out


def dot(a,b):
    return sum(map(int.__mul__,a,b))


def rho(a,b):
    if len(a)!=len(b):
        raise ValueError("Rank lengths")
    x,y=ranks(a),ranks(b)
    den=sqrt(dot(x,x)*dot(y,y))
    return dot(x,y)/den if den else None


@lru_cache(None)
def indices(n,anchor):
    if anchor:
        return list(permutations(range(n-1)))
    pairs=list(combinations(range(n),2))
    lookup={edge:i for i,(a,b) in enumerate(pairs) for edge in ((a,b),(b,a))}
    return [tuple(lookup[p[a],p[b]] for a,b in pairs) for p in permutations(range(n))]


def exact(a,b,n=8,anchor=False):
    perm=indices(n,anchor)
    if len(a)!=len(perm[0]) or len(a)!=len(b):
        raise ValueError("Unexpected pair order")
    x,y=ranks(a),ranks(b)
    if not any(x) or not any(y):
        return None
    observed=abs(dot(x,y))
    hits=sum(abs(dot(x,itemgetter(*p)(y)))>=observed for p in perm)
    return hits/len(perm)


def holm(p):
    order=sorted(range(len(p)),key=lambda i:p[i])
    out=[None]*len(p)
    last=0
    for j,i in enumerate(order):
        last=min(1,max(last,p[i]*(len(p)-j)))
        out[i]=last
    return out
