import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from decoder import DecoderError, answer, extract

LEVEL1 = ["bill_id", "json"]
LEVEL2 = ["bill_id", "question_id", "question", "answer"]


def read_template(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != columns:
            raise DecoderError(f"Unexpected columns in {path}.")
        rows = list(reader)
    if not rows or any(None in row or None in row.values() for row in rows):
        raise DecoderError(f"Missing or malformed rows in {path}.")
    return rows


def run(test, output):
    extraction = read_template(test / "csv" / "level1.csv", LEVEL1)
    questions = read_template(test / "csv" / "level2.csv", LEVEL2)
    grouped = defaultdict(list)
    for row in questions:
        grouped[row["bill_id"]].append(row)
    bill_ids = [row["bill_id"] for row in extraction]
    if set(bill_ids) != grouped.keys() or len(set(bill_ids)) != len(bill_ids):
        raise DecoderError("The templates must contain matching bill IDs and one Level 1 row per bill.")
    images = defaultdict(list)
    for path in (test / "bills").iterdir():
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            images[path.stem].append(path)
    for bill_id in bill_ids:
        if len(images[bill_id]) != 1:
            raise DecoderError(f"Expected exactly one image for {bill_id}.")

    for row in extraction:
        bill_id = row["bill_id"]
        print(f"Decoding {bill_id}", flush=True)
        image = images[bill_id][0].read_bytes()
        try:
            bill = extract(image)
            entries = grouped[bill_id]
            responses = answer(image, bill, [entry["question"] for entry in entries])
        except DecoderError as error:
            raise DecoderError(f"{bill_id}: {error}") from error
        row["json"] = json.dumps(bill, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        for entry, response in zip(entries, responses):
            entry["answer"] = response

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as staging:
        for name, columns, rows in (
            ("level1.csv", LEVEL1, extraction), ("level2.csv", LEVEL2, questions)
        ):
            with (Path(staging) / name).open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows)
        for name in ("level1.csv", "level2.csv"):
            (Path(staging) / name).replace(output / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate both challenge CSV files.")
    parser.add_argument("--test", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.test, args.output)
    except (OSError, ValueError, csv.Error, DecoderError) as error:
        parser.exit(1, f"{error}\n")
