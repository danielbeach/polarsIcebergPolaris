"""Shared helper for connecting to the Polaris REST catalog from inside Docker."""

import os

from pyiceberg.catalog.rest import RestCatalog

POLARIS_URI = os.environ.get("POLARIS_URI", "http://polaris:8181/api/catalog")
CATALOG_NAME = os.environ.get("CATALOG_NAME", "polars_demo")
CLIENT_ID = os.environ.get("CLIENT_ID", "root")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET", "s3cr3t")

NAMESPACE = "demo"
TABLE = f"{NAMESPACE}.taxi_rides"
SINK_TABLE = f"{NAMESPACE}.sensor_readings"


def get_catalog() -> RestCatalog:
    props = {
        "uri": POLARIS_URI,
        "warehouse": CATALOG_NAME,
        "credential": f"{CLIENT_ID}:{CLIENT_SECRET}",
        "scope": "PRINCIPAL_ROLE:ALL",
        "header.X-Iceberg-Access-Delegation": "vended-credentials",
        "s3.region": "us-west-2",
    }
    # Fallback if Polaris credential vending misbehaves with MinIO:
    # set DIRECT_S3=1 to bypass vending and talk to MinIO with root creds.
    if os.environ.get("DIRECT_S3"):
        props.update(
            {
                "s3.endpoint": "http://minio:9000",
                "s3.access-key-id": "minio_root",
                "s3.secret-access-key": "m1n1opwd",
                "s3.path-style-access": "true",
            }
        )
    return RestCatalog("polaris", **props)


def storage_options_from(table) -> dict:
    """Translate the table's PyIceberg FileIO properties (including Polaris
    vended credentials) into object-store keys for Polars' native Rust IO,
    which does not read credentials from the PyIceberg table object."""
    props = table.io.properties
    options = {
        "aws_endpoint_url": props.get("s3.endpoint"),
        "aws_access_key_id": props.get("s3.access-key-id"),
        "aws_secret_access_key": props.get("s3.secret-access-key"),
        "aws_session_token": props.get("s3.session-token"),
        "aws_region": props.get("s3.region", "us-west-2"),
        "aws_allow_http": "true",
    }
    return {k: v for k, v in options.items() if v is not None}
