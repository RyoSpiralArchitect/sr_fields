"""A single attempt per ID, with synchronized admission after pacing."""
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import json
import os
from threading import Event, Lock
import time

REJECTIONS = (400, 401, 403, 404, 422, 429)


class Paused(RuntimeError):
    """Stop admitting work and preserve every admitted job."""


def guarded(transport, parse, metadata, checks, workers, probe_only=False):
    """Interface of the existing journal runner, including its first-attempt checks."""
    def run(db, jobs, budget, pace, rates, label, _workers, *, network_failure_limit=8):
        prior = list(db.execute("SELECT id,request_sha256,http FROM attempt ORDER BY rowid"))
        n = len(prior)
        if [(k, digest) for k, digest, _ in prior] != [(j[0], transport.sha(j[2])) for j in jobs[:n]]:
            raise ValueError("Journal is not an exact prefix of this schedule")
        if sum(j[4] for j in jobs) > budget:
            raise ValueError("Scheduled cost bound exceeds the study limit")
        if any(http in REJECTIONS for _, _, http in prior):
            raise Paused("A previous rejection is final for this inventory")
        if n == len(jobs):
            return
        if probe_only and n:
            raise Paused("The first probe has already been attempted")
        for (k, model, *_rest) in jobs[:min(n, checks)]:
            http, error, body = db.execute("SELECT http,error,body FROM attempt WHERE id=?", (k,)).fetchone()
            if parse(label, metadata[k], dict(http=http,error=error,body=body,model=model))[0] != "completed":
                raise Paused("A failed format check remains on record")

        client = transport.Transport(os.environ.get("OPENAI_API_KEY"))
        pacer = transport.Pacer(pace)
        admission = Lock()
        stopped = Event()
        recent = deque(maxlen=64)
        pending = {}
        last_report = time.monotonic()
        limit = 1 if probe_only else len(jobs)
        # Recheck at least the first untouched request on every explicit resume.
        serial_end = max(n+1, checks)

        def send(body):
            result = client.send(body)
            if result[0] in REJECTIONS:
                with admission:
                    stopped.set()
            return result

        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                while pending or (n < limit and not stopped.is_set()):
                    while n < limit and len(pending) < workers and not stopped.is_set():
                        key, model, raw, tokens, cap = jobs[n]
                        pacer.wait(tokens)
                        # A worker may have received a rejection while this thread waited.
                        with admission:
                            if stopped.is_set():
                                break
                            with db:
                                db.execute("INSERT INTO attempt(id,model,request_sha256,max_cost,started) "
                                           "VALUES (?,?,?,?,?)",
                                           (key, model, transport.sha(raw), cap, time.time()))
                            pending[pool.submit(send, raw)] = (key, model, n < serial_end)
                        n += 1
                        if n <= serial_end:
                            break
                    if not pending:
                        break
                    done, _ = wait(pending, return_when=FIRST_COMPLETED)
                    writes = []
                    for fut in done:
                        key, model, probe = pending.pop(fut)
                        http, error, body, request_id, retry_after, elapsed = fut.result()
                        writes.append((http, error, body, request_id, elapsed, key))
                        if http == 503:
                            pacer.backoff(retry_after)
                        recent.append(http is None)
                        if network_failure_limit and len(recent) == 64 and sum(recent) >= network_failure_limit:
                            stopped.set()
                        if probe:
                            record = dict(http=http, error=error, body=body, model=model)
                            if parse(label,metadata[key],record)[0] != "completed":
                                stopped.set()
                    with db:
                        db.executemany("UPDATE attempt SET http=?,error=?,body=?,request_id=?,seconds=? WHERE id=?", writes)
                    if time.monotonic()-last_report >= 30:
                        print(json.dumps(transport.progress(db)), flush=True)
                        last_report = time.monotonic()
        finally:
            client.close()
        if stopped.is_set():
            raise Paused("Stopped after a rejection, a failed probe or sustained network errors. " +
                         json.dumps(transport.progress(db)))
        if probe_only:
            raise Paused("Initial probe passed. No other request sent.")
    return run
