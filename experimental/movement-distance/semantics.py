"""One pre-outcome batch of word and literal-ID embeddings. Keep only distances public."""
from pathlib import Path
import hashlib,http.client,itertools,json,math,os,sys

HERE=Path(__file__).resolve().parent
RAW=HERE.parents[1]/".runs"/HERE.name
WORDS=("Heart","Emotion","Feeling","Mind","Body","Hand","Stone","Metal","Veln")
IDS=tuple(x+"Field" for x in WORDS)
MODEL="text-embedding-3-small"
REQUEST=json.dumps(dict(model=MODEL,input=WORDS+IDS,encoding_format="float"),
                   separators=(",",":")).encode()
PATH=HERE/"distances.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def distance(a,b):
    dot=lambda x,y:math.fsum(i*j for i,j in zip(x,y,strict=True))
    return round(1-dot(a,b)/math.sqrt(dot(a,a)*dot(b,b)),12)


def project(raw):
    r=json.loads(raw)
    v=[item["embedding"] for item in sorted(r["data"],key=lambda x:x["index"])]
    if (r["model"]!=MODEL or sorted(x["index"] for x in r["data"])!=list(range(18))
        or any(len(x)!=1536 or not all(map(math.isfinite,x)) for x in v)):
        raise ValueError("Invalid embedding batch")
    pairs=[dict(a=WORDS[i],b=WORDS[j],word=distance(v[i],v[j]),literal=distance(v[i+9],v[j+9]))
           for i,j in itertools.combinations(range(9),2)]
    if any(not 0<x[k]<=2 for x in pairs for k in ("word","literal")):
        raise ValueError("Invalid distance")
    return dict(model=MODEL,inputs=WORDS+IDS,dimensions=len(v[0]),usage=r["usage"],
                request_sha256=sha(REQUEST),response_sha256=sha(raw),pairs=pairs)


def acquire():
    RAW.mkdir(mode=0o700,parents=True,exist_ok=True)
    key=os.environ["OPENAI_API_KEY"]
    if not key or key.encode() in REQUEST or PATH.exists():
        raise ValueError("Check inputs")
    with (RAW/"embedding.request").open("xb") as out:
        out.write(REQUEST)
    conn=http.client.HTTPSConnection("api.openai.com",timeout=75)
    try:
        conn.request("POST","/v1/embeddings",REQUEST,{"Content-Type":"application/json","Authorization":"Bearer "+key})
        resp=conn.getresponse()
        raw=resp.read(2000001)
        if len(raw)>2000000 or key.encode() in raw:
            raise ValueError("Guarded response")
        with (RAW/"embedding.response").open("xb") as out:
            out.write(raw)
        if resp.status!=200:
            raise ValueError("Embedding HTTP "+str(resp.status))
    finally:
        conn.close()
    with PATH.open("x") as out:
        out.write(json.dumps(project(raw),indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    if sys.argv[1:]==["acquire"]:
        acquire()
    elif sys.argv[1:]!=["replay"]:
        raise SystemExit("Specify acquire or replay")
    output=project((RAW/"embedding.response").read_bytes())
    if json.loads(json.dumps(output))!=json.loads(PATH.read_bytes()):
        raise ValueError("Distance projection changed")
    print(output["usage"],len(output["pairs"]))
    print([(x["b"],round(x["word"],3),round(x["literal"],3)) for x in output["pairs"][:8]])
