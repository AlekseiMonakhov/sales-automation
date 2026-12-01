"""Fixture-based smoke test for the sales pipeline."""
import csv
import os
import sys
import tempfile

from process_sales import (
    read_sales, clean_sales, deduplicate, aggregate, check_invariants, write_output,
)

TEST_INPUT = "test_input.csv"
TEST_EXPECTED = "test_expected.csv"


def main() -> int:
    df = read_sales(TEST_INPUT)
    df = clean_sales(df)
    df = deduplicate(df)
    agg = aggregate(df)
    check_invariants(df, agg)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as tmp:
        tmp_path = tmp.name

    try:
        write_output(agg, tmp_path)
        with open(tmp_path, newline="", encoding="utf-8") as f:
            actual = list(csv.DictReader(f))
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    with open(TEST_EXPECTED, newline="", encoding="utf-8") as f:
        expected = list(csv.DictReader(f))

    if len(actual) != len(expected):
        print(f"FAIL: {len(actual)} rows, expected {len(expected)}")
        return 1

    errors = []
    for i, (a, e) in enumerate(zip(actual, expected), start=2):
        for k in ("sku", "order_date"):
            if a[k] != e[k]:
                errors.append(f"row {i}: {k}={a[k]!r} != {e[k]!r}")
        if int(a["orders"]) != int(e["orders"]):
            errors.append(f"row {i}: orders={a['orders']} != {e['orders']}")
        if abs(float(a["revenue"]) - float(e["revenue"])) > 1e-6:
            errors.append(f"row {i}: revenue={a['revenue']} != {e['revenue']}")

    if errors:
        print("FAIL:")
        for er in errors[:10]:
            print(f"  {er}")
        return 1

    print(f"OK: {len(actual)} rows match expected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
