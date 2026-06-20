"""Read the Iceberg table with polars.scan_iceberg.

Covers: full scan, filter (predicate pushdown), column projection,
and time travel via snapshot_id.
"""

import polars as pl

from catalog import TABLE, get_catalog, storage_options_from


def main() -> None:
    catalog = get_catalog()
    table = catalog.load_table(TABLE)
    so = storage_options_from(table)

    lf = pl.scan_iceberg(table, storage_options=so)

    full = lf.collect()
    print(f"Full scan: {full.height} rows")
    print(full.head())
    assert full.height == 10, f"expected 10 rows, got {full.height}"

    cheap = lf.filter(pl.col("fare") < 10.0).collect()
    print(f"Filter fare < 10: {cheap.height} rows")
    assert cheap.height == 4, f"expected 4 rows under $10, got {cheap.height}"

    drivers = lf.select("driver").unique().collect()
    print(f"Projection - distinct drivers: {sorted(drivers['driver'].to_list())}")
    assert drivers.height == 4, f"expected 4 distinct drivers, got {drivers.height}"

    # Time travel: first append snapshot should hold only 5 rows.
    snapshots = sorted(table.snapshots(), key=lambda s: s.timestamp_ms)
    assert len(snapshots) >= 2, "expected at least 2 snapshots from the two appends"
    first_snapshot = snapshots[0]
    old = pl.scan_iceberg(
        table, snapshot_id=first_snapshot.snapshot_id, storage_options=so
    ).collect()
    print(f"Snapshot {first_snapshot.snapshot_id} (time travel): {old.height} rows")
    assert old.height == 5, f"expected 5 rows in first snapshot, got {old.height}"

    print("scan_iceberg read OK.")


if __name__ == "__main__":
    main()
