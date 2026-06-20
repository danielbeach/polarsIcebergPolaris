"""Stream a larger LazyFrame into a second Iceberg table with LazyFrame.sink_iceberg.

sink_iceberg executes the lazy query with the streaming engine and writes the
result without materializing the whole frame in memory.
"""

import polars as pl
from pyiceberg.schema import Schema
from pyiceberg.types import DoubleType, LongType, NestedField, StringType

from catalog import NAMESPACE, SINK_TABLE, get_catalog, storage_options_from

N_ROWS = 1_000_000

SCHEMA = Schema(
    NestedField(1, "reading_id", LongType(), required=False),
    NestedField(2, "sensor", StringType(), required=False),
    NestedField(3, "value", DoubleType(), required=False),
)


def main() -> None:
    catalog = get_catalog()
    catalog.create_namespace_if_not_exists(NAMESPACE)

    if catalog.table_exists(SINK_TABLE):
        catalog.drop_table(SINK_TABLE)
    table = catalog.create_table(SINK_TABLE, schema=SCHEMA)
    print(f"Created sink table '{SINK_TABLE}'.")

    lf = (
        pl.LazyFrame({"reading_id": pl.int_range(0, N_ROWS, eager=True)})
        .with_columns(
            sensor=pl.format("sensor_{}", pl.col("reading_id") % 10),
            value=(pl.col("reading_id") * 0.001).sin(),
        )
        .cast({"reading_id": pl.Int64})
    )

    so = storage_options_from(table)
    lf.sink_iceberg(table, mode="append", storage_options=so)
    table.refresh()
    print(f"Sank {N_ROWS:,} rows via sink_iceberg.")

    count = pl.scan_iceberg(table, storage_options=so).select(pl.len()).collect().item()
    print(f"Row count via scan_iceberg: {count:,}")
    assert count == N_ROWS, f"expected {N_ROWS} rows, got {count}"

    per_sensor = (
        pl.scan_iceberg(table, storage_options=so)
        .group_by("sensor")
        .len()
        .sort("sensor")
        .collect()
    )
    print(per_sensor)
    print("sink_iceberg streaming write OK.")


if __name__ == "__main__":
    main()
