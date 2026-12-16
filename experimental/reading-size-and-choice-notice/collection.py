"""Verify the public source inventory against the exact pre-collection manifest."""
from hashlib import sha256
import json
from pathlib import Path

FROZEN_MANIFEST = "3ed62d554aa5b778b59b6ea837da84a63ddf79dbb56fd50e19cb691d3d8379a0"
FROZEN_COMPILER = "fc99790625ee14212096d2ff175be8f1eafe8b7249e2446980597d9f665b3f19"


def acquisition_digest(lock_path):
    payload = lock_path.read_bytes()
    if sha256(payload).hexdigest() == FROZEN_MANIFEST:
        return FROZEN_MANIFEST
    public = json.loads(payload)
    sources = public.pop("sources")
    compiler_path = Path(lock_path).with_name("design.py")
    compiler_key = f"{compiler_path.parent.name}/design.py"
    if sha256(compiler_path.read_bytes()).hexdigest() != sources[compiler_key]:
        raise ValueError("Public compiler and inventory disagree")
    # Only the public inventory heading was renamed after the run. Reconstruct the
    # original compiler and manifest byte-for-byte and check both pre-run digests.
    new = b"per_wave_budget_usd=BUDGET, rate_card=RATES, sources={"
    old = b"per_wave_budget_usd=BUDGET, rate_card=RATES, source_sha256={"
    compiler = compiler_path.read_bytes()
    if compiler.count(new) != 1 or sha256(compiler.replace(new, old)).hexdigest() != FROZEN_COMPILER:
        raise ValueError("The public compiler differs beyond the inventory heading")
    sources[compiler_key] = FROZEN_COMPILER
    public["source_sha256"] = sources
    raw = (json.dumps(public, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()
    if sha256(raw).hexdigest() != FROZEN_MANIFEST:
        raise ValueError("The public inventory does not reconstruct the pre-collection manifest")
    return FROZEN_MANIFEST
