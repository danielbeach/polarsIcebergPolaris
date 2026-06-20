"""Create a namespace and an Iceberg table in the Polaris catalog via PyIceberg.

Idempotent: drops and recreates the table so every run starts clean.
"""

from pyiceberg.schema import Schema
from pyiceberg.types import (
    DoubleType,
    LongType,
    NestedField,
    StringType,
    TimestampType,
)

from catalog import NAMESPACE, TABLE, get_catalog

# All fields optional: Polars exports Arrow fields as nullable, and PyIceberg
# rejects appending a nullable column to a required Iceberg field.
SCHEMA = Schema(
    NestedField(1, "ride_id", LongType(), required=False),
    NestedField(2, "driver", StringType(), required=False),
    NestedField(3, "fare", DoubleType(), required=False),
    NestedField(4, "pickup_ts", TimestampType(), required=False),
)


def main() -> None:
    catalog = get_catalog()

    catalog.create_namespace_if_not_exists(NAMESPACE)
    print(f"Namespace '{NAMESPACE}' ready.")

    if catalog.table_exists(TABLE):
        catalog.drop_table(TABLE)
        print(f"Dropped existing table '{TABLE}'.")

    table = catalog.create_table(TABLE, schema=SCHEMA)
    print(f"Created table '{TABLE}' at {table.location()}")
    print(table.schema())


if __name__ == "__main__":
    main()
