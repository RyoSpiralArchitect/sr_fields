"""Recreate the order-blinded reading packet and verify the deposited annotations."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from corpus import observations


# Final labels in frozen form-ID order. The IDs and texts are checked against both ledgers.
LABELS_SHA256 = "d51d1c39fe93d6b1a3d9f6f5f79d087ffcc8b4eeccd01fc57382b68d6722d0ff"


def forms():
    texts = {r["text"] for r in observations()
             if r["task"] == "choice" and r["status"] == "completed" and r["language"] == "ja"
             and r["order"] in {"321", "231"} and r["choice"] == "1"}
    def key(text):
        return sha256(("reason-role-1|" + text).encode()).digest()
    return {f"F{i:04d}": text for i, text in enumerate(sorted(texts, key=key), 1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, help="Write an unlabeled ID/text packet to a new file")
    args = parser.parse_args()
    inventory = forms()
    if args.packet:
        with args.packet.open("x", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["id", "text"])
            writer.writerows(inventory.items())
        return
    with (HERE / "labels.csv").open(encoding="utf-8", newline="") as f:
        readings = list(csv.DictReader(f))
    if list(inventory.items()) != [(r["id"], r["text"]) for r in readings]:
        raise ValueError("Reading IDs or text differ from the two source ledgers")
    labels = {"direct", "mixed", "ambiguous", "explanation"}
    for row in readings:
        if any(row[col] not in labels for col in ("reader_a", "reader_b", "label")):
            raise ValueError(f"Unknown reading for {row['id']}")
        if not row["reader_a"] == row["reader_b"] == row["label"]:
            raise ValueError(f"Reader votes and final label disagree for {row['id']}")
    ordered_labels = "\n".join(row["label"] for row in readings)
    if sha256(ordered_labels.encode("ascii")).hexdigest() != LABELS_SHA256:
        raise ValueError("Final labels differ from the deposited panel")
    print(f"Verified {len(readings)} distinct texts. Both readers and the final label agree on every text.")


if __name__ == "__main__":
    main()
