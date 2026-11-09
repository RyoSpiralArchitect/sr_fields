# When the requested kind of help changes

Four English inputs cross a project deadline and a story opening with requests to listen or offer one concrete next step. Each uses all 4,096 Field combinations (including common-only), three seeds, and the same GPT-4.1 mini snapshot and generation settings as the earlier studies. Total: **49,152 new generation slots**.

The [frozen plan](plan.md), [exact inputs](protocol.json), [wording indicators](measures.py) and [design lock](design-lock.json) precede generation. Each seed has its own batch containing every case and mask. All matched comparisons stay within a seed's batch. The earlier three-prompt study remains a historical reference.

From the repository root, with the original private run and an already authorized environment key available:

```sh
python3 -I -S experimental/context-intent/run.py prepare
python3 -I -S experimental/context-intent/run.py submit --seed 101
python3 -I -S experimental/context-intent/run.py status --seed 101
python3 -I -S experimental/context-intent/run.py collect --seed 101
```

Repeat status/collect until a batch is terminal, then proceed to seed 202 and 303. Each submission is exclusive and billable. Never delete markers to replay an ambiguous submission. Request bytes are verified again after upload. No failed or missing generation is retried. Preparation is offline; the token upper estimate uses the prior run's recorded usage plus a conservative per-byte allowance.

The local transfer encountered a TLS failure on its first large single-file upload, followed by HTTP 500 during multipart completion for each seed. All original attempts and part receipts are retained privately. `file_transfer.py --seed <seed>` provides an alternate curl-based file transfer, checks for an already registered matching file first, and verifies remote bytes before recording the upload. It does not create model generations. Authentication is passed on stdin and never printed or placed in command arguments. This recovery leaves request bytes and the one-attempt generation rule unchanged.

After all three batches are collected:

```sh
python3 -I experimental/context-intent/analyze.py
python3 -I experimental/context-intent/decode.py
python3 -I experimental/context-intent/spectrum.py
python3 -I -S experimental/context-intent/verify.py
python3 -I experimental/context-intent/artifact.py
```

Analysis uses NumPy, scikit-learn and Matplotlib. Verification uses only Python's standard library and the per-slot measurement table. Provider raw responses stay in ignored `.runs/context-intent/`; the final standalone reader includes only reply strings, Field masks, seeds, inputs and aggregate measurements. It makes no API calls.

The indicators describe surface wording. In particular, a suggestion expression can occur in negation, and action vocabulary alone does not establish a useful or requested action. Read examples alongside the tables. No human annotations or general-purpose empathy score are claimed. A [secondary composition-order diagnostic](spectrum-plan.md), specified before outputs arrived, describes additive versus higher-order variation and reports cross-repeat sensitivity.

## Current execution state

The 49,152-slot design and analysis tools are prepared and tested, but no generation batch is recorded locally and no new outputs have been collected. Input transfers failed, and the subsequent read-only reconciliation encountered DNS resolution failure for api.openai.com. Interrupted alternate file transfers have an unresolved remote state. No local transfer or controller process remains active. See execution-status.json. Reconcile remote files and batches against the frozen hashes before resuming; do not delete attempt markers. No empirical results or new built reader are available yet.
