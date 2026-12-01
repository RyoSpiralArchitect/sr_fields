"""Send the locked Standard API sweep and journal one attempt per slot."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import closing
import http.client
import json
import os
from pathlib import Path
import sqlite3
import ssl
import sys
from threading import local, Lock
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from prepare import RUN, body_for, load_frozen, packed, sha, slot_rows, upper_tokens

WORKERS = 96


class Transport:
    def __init__(self, key):
        if not key or any(c in key for c in '\r\n'):
            raise ValueError('A usable OPENAI_API_KEY is required')
        self.secret = key.encode()
        self.headers = {'Authorization':'Bearer '+key,'Content-Type':'application/json'}
        self.context = ssl.create_default_context()
        self.local = local()
        self.connections = []
        self.lock = Lock()

    def send(self, body):
        start = time.monotonic()
        if self.secret in body:
            raise ValueError('Credential output guard rejected the request')
        connection = getattr(self.local,'connection',None)
        if connection is None:
            connection = http.client.HTTPSConnection('api.openai.com',timeout=35,context=self.context)
            self.local.connection = connection
            with self.lock:
                self.connections.append(connection)
        try:
            connection.request('POST','/v1/chat/completions',body,self.headers)
            response = connection.getresponse()
            raw = response.read(300_001)
            if len(raw)>300_000 or self.secret in raw:
                connection.close()
                return response.status,'response_guard',None,None,None,time.monotonic()-start
            retry_after = response.getheader('Retry-After')
            return response.status,None,raw,response.getheader('x-request-id'),retry_after,time.monotonic()-start
        except (OSError,http.client.HTTPException) as exc:
            connection.close()
            return None,type(exc).__name__,None,None,None,time.monotonic()-start

    def close(self):
        for connection in self.connections:
            connection.close()


def meter(payload, rates):
    try:
        u = (json.loads(payload).get('usage') or {}) if payload else {}
    except (ValueError,AttributeError):
        return None
    if not u:
        return None
    d = u.get('prompt_tokens_details') or {}
    cached, written = d.get('cached_tokens',0),d.get('cache_write_tokens',0)
    inp,out = u['prompt_tokens'],u['completion_tokens']
    if not 0<=cached+written<=inp or out<0:
        raise ValueError('Inconsistent usage counters in the receipt')
    usage = dict(input=inp,output=out,cached=cached,cache_write=written,
                 reasoning=(u.get('completion_tokens_details') or {}).get('reasoning_tokens',0))
    cost = (rates['input']*(inp-cached-written)+rates['cached']*cached
            +rates['cache_write']*written+rates['output']*out)/1e6
    return usage,cost


class Pacer:
    def __init__(self, protocol):
        self.per_request = 1/protocol['requests_per_second']
        self.per_token = 60/protocol['tokens_per_minute']
        self.ready = 0.

    def wait(self, tokens):
        delay = self.ready-time.monotonic()
        if delay>0:
            time.sleep(delay)
        self.ready = time.monotonic()+max(self.per_request,tokens*self.per_token)

    def backoff(self, value):
        try:
            seconds = float(value)
        except (ValueError,TypeError):
            seconds = 2.
        self.ready = max(self.ready,time.monotonic()+min(60,max(0,seconds)))


def connect_journal(name, directory=RUN):
    path = directory/f'{name}.sqlite3'
    if not path.exists():
        with path.open('xb'):
            path.chmod(0o600)
    db = sqlite3.connect(path,timeout=10)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS meta(name TEXT PRIMARY KEY,value TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS attempt(id TEXT PRIMARY KEY,model TEXT NOT NULL,request_sha256 TEXT NOT NULL,'
               'max_cost REAL NOT NULL,started REAL NOT NULL,http INT,error TEXT,body BLOB,request_id TEXT,seconds REAL)')
    return db


def ensure_identity(db, identity):
    with db:
        db.execute('INSERT OR IGNORE INTO meta VALUES (?,?)',('request_inventory_sha256',identity))
        if db.execute('SELECT value FROM meta WHERE name=?',('request_inventory_sha256',)).fetchone()!=(identity,):
            raise ValueError('The journal belongs to another request inventory')


def progress(db):
    counts = dict(db.execute("SELECT CASE WHEN http IS NOT NULL THEN CAST(http AS TEXT) "
                            "ELSE COALESCE(error,'unsealed') END,COUNT(*) FROM attempt GROUP BY 1"))
    return dict(attempts=sum(counts.values()),responses=counts)


def run_jobs(db, jobs, budget, protocol, rates, label, workers, *, network_failure_limit=None):
    """Consume (id, model, bytes, token allowance, cost allowance) in frozen order."""
    attempted = set()
    committed = 0.
    for key,model,max_cost,body in db.execute('SELECT id,model,max_cost,body FROM attempt'):
        attempted.add(key)
        measured = meter(body,rates[model])
        committed += measured[1] if measured is not None else max_cost
    jobs = (r for r in jobs if r[0] not in attempted)
    pacing = Pacer(protocol)
    transport = Transport(os.environ.get('OPENAI_API_KEY'))
    exhausted = False
    reserved = 0.
    fatal = None
    last_report = 0.
    futures = {}
    recent = deque(maxlen=64)
    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            while futures or not exhausted:
                while len(futures)<workers and not exhausted:
                    task = next(jobs,None)
                    if task is None:
                        exhausted = True
                        break
                    key,model,body,tokens,cap = task
                    if committed+reserved+cap>budget:
                        exhausted = True
                        fatal = 'generation allowance would be exceeded'
                        break
                    pacing.wait(tokens)
                    with db:
                        db.execute('INSERT INTO attempt(id,model,request_sha256,max_cost,started) VALUES (?,?,?,?,?)',
                                   (key,model,sha(body),cap,time.time()))
                    future = pool.submit(transport.send,body)
                    futures[future] = key,model,cap
                    reserved += cap
                if not futures:
                    break
                completed,_ = wait(futures,return_when=FIRST_COMPLETED)
                writes = []
                for future in completed:
                    key,model,cap = futures.pop(future)
                    status,error,body,request_id,retry_after,seconds = future.result()
                    writes.append((status,error,body,request_id,seconds,key))
                    reserved -= cap
                    measured = meter(body,rates[model])
                    committed += measured[1] if measured is not None else cap
                    if status in (429,503):
                        pacing.backoff(retry_after)
                    if status in (400,401,403,404,422):
                        exhausted = True
                        fatal = f'provider rejected a request with HTTP {status}'
                    if network_failure_limit is not None:
                        recent.append(status is None)
                        if len(recent) == recent.maxlen and sum(recent) >= network_failure_limit and fatal is None:
                            exhausted = True
                            fatal = 'sustained transport failures; in-flight slots were drained'
                with db:
                    db.executemany('UPDATE attempt SET http=?,error=?,body=?,request_id=?,seconds=? WHERE id=?',writes)
                if time.monotonic()-last_report>=25:
                    print(json.dumps({'run':label,**progress(db),'usage_guard_usd':round(committed,4)}),flush=True)
                    last_report = time.monotonic()
    finally:
        transport.close()
    result = progress(db)
    print(json.dumps({'run':label,**result,'usage_guard_usd':round(committed,4)}),flush=True)
    if fatal:
        raise RuntimeError(f'Run stopped before issuing the remaining slots: {fatal}')
    return result


def generation_jobs(protocol):
    for row in slot_rows(protocol):
        request = body_for(row,protocol)
        model = row['model']
        tokens = upper_tokens(row,request,protocol)
        rate = protocol['rates'][model]
        cap = (tokens*rate['cache_write']+request['max_completion_tokens']*rate['output'])/1e6
        yield row['id'],model,packed(request),tokens+request['max_completion_tokens'],cap


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('start','status'))
    args = parser.parse_args()
    protocol,design = load_frozen()
    if args.action=='status':
        path = RUN/'generation.sqlite3'
        if path.is_file():
            with closing(sqlite3.connect(f'{path.as_uri()}?mode=ro',uri=True)) as db:
                print(json.dumps(progress(db)))
        else:
            print(json.dumps({'attempts':0,'responses':{}}))
        return
    with closing(sqlite3.connect(RUN/'scheduler.sqlite3',timeout=0)) as lock:
        lock.execute('BEGIN EXCLUSIVE')
        with closing(connect_journal('generation')) as db:
            ensure_identity(db,design['requests_sha256'])
            result = run_jobs(db,generation_jobs(protocol),protocol['generation_budget_usd'],protocol,
                              protocol['rates'],'generation',WORKERS)
        if result['attempts']!=design['requests']:
            raise ValueError('The journal does not cover the entire frozen generation inventory')


if __name__=='__main__':
    main()
