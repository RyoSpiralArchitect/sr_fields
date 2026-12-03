"""Recreate the order-blinded reading packet and verify the deposited annotations."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from corpus import observations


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
    agreements = sum(r["reader_a"] == r["reader_b"] for r in readings)
    print(f"Verified {len(readings)} distinct texts. Readers agreed on {agreements}.")


if __name__ == "__main__":
    main()
