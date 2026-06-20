"""Append Polars DataFrames to the Iceberg table with DataFrame.write_iceberg.

Writes the same batch twice in append mode and asserts the row count doubles.
"""

from datetime import datetime

import polars as pl

from catalog import TABLE, get_catalog, storage_options_from


def make_batch() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "ride_id": [1, 2, 3, 4, 5],
            "driver": ["ada", "linus", "grace", "ada", "rita"],
            "fare": [12.50, 8.75, 23.10, 5.00, 17.40],
            "pickup_ts": [datetime(2026, 6, 12, 8, m) for m in range(5)],
        },
        schema={
            "ride_id": pl.Int64,
            "driver": pl.String,
            "fare": pl.Float64,
            "pickup_ts": pl.Datetime("us"),
        },
    )


def count_rows(table) -> int:
    # storage_options: Polars' native Rust reader does not pick up the S3
    # endpoint/credentials Polaris vends on the PyIceberg table object.
    return (
        pl.scan_iceberg(table, storage_options=storage_options_from(table))
        .select(pl.len())
        .collect()
        .item()
    )


def main() -> None:
    catalog = get_catalog()
    table = catalog.load_table(TABLE)
    df = make_batch()

    df.write_iceberg(table, mode="append")
    table.refresh()
    after_first = count_rows(table)
    print(f"After first append: {after_first} rows")

    df.write_iceberg(table, mode="append")
    table.refresh()
    after_second = count_rows(table)
    print(f"After second append: {after_second} rows")

    assert after_first == 5, f"expected 5 rows after first append, got {after_first}"
    assert after_second == 10, f"expected 10 rows after second append, got {after_second}"
    print("write_iceberg append OK.")


if __name__ == "__main__":
    main()
