"""Overwrite the Iceberg table with DataFrame.write_iceberg(mode="overwrite")."""

from datetime import datetime

import polars as pl

from catalog import TABLE, get_catalog, storage_options_from


def main() -> None:
    catalog = get_catalog()
    table = catalog.load_table(TABLE)
    so = storage_options_from(table)

    before = pl.scan_iceberg(table, storage_options=so).select(pl.len()).collect().item()
    print(f"Rows before overwrite: {before}")

    replacement = pl.DataFrame(
        {
            "ride_id": [100, 101],
            "driver": ["margaret", "edsger"],
            "fare": [42.00, 13.37],
            "pickup_ts": [datetime(2026, 6, 12, 9, 0), datetime(2026, 6, 12, 9, 30)],
        },
        schema={
            "ride_id": pl.Int64,
            "driver": pl.String,
            "fare": pl.Float64,
            "pickup_ts": pl.Datetime("us"),
        },
    )
    replacement.write_iceberg(table, mode="overwrite")
    table.refresh()

    after = pl.scan_iceberg(table, storage_options=so).collect()
    print(f"Rows after overwrite: {after.height}")
    print(after)

    assert after.height == 2, f"expected 2 rows after overwrite, got {after.height}"
    assert set(after["ride_id"].to_list()) == {100, 101}, "old rows still present"
    print("write_iceberg overwrite OK.")


if __name__ == "__main__":
    main()
