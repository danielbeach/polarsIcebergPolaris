# Polars + Apache Iceberg + Apache Polaris

Self-contained Docker playground for testing Polars' native Iceberg integration
against an [Apache Polaris](https://polaris.apache.org/) REST catalog, with
MinIO as S3-compatible storage.

Exercises the three Polars Iceberg APIs:

- [`polars.scan_iceberg`](https://docs.pola.rs/api/python/dev/reference/api/polars.scan_iceberg.html) — lazy reads, predicate pushdown, projection, time travel
- [`DataFrame.write_iceberg`](https://docs.pola.rs/api/python/dev/reference/api/polars.DataFrame.write_iceberg.html) — append and overwrite
- [`LazyFrame.sink_iceberg`](https://docs.pola.rs/api/python/dev/reference/api/polars.LazyFrame.sink_iceberg.html) — streaming write of 1M rows

## Architecture

```
┌──────────┐   REST (8181)   ┌─────────┐
│  client  │ ──────────────> │ Polaris │  catalog metadata
│ (polars+ │                 └────┬────┘
│pyiceberg)│   S3 API (9000)      │ vended credentials
│          │ ──────────────> ┌────▼────┐
└──────────┘                 │  MinIO  │  parquet + iceberg metadata
                             └─────────┘
```

Five compose services: `minio`, `setup-bucket` (creates `warehouse` bucket),
`polaris`, `polaris-setup` (creates catalog `polars_demo` + grants via the
management API), and `client` (Python 3.12 with polars + pyiceberg).

## Run

```bash
make demo     # start everything, run all 5 test scripts, print summary
```

Other targets:

```bash
make up       # just start minio + polaris + catalog bootstrap
make shell    # interactive python REPL in the client container
make logs     # follow service logs
make down     # stop
make clean    # stop and delete volumes (wipes all table data)
```

Run a single script:

```bash
docker compose run --rm client python 03_read_scan.py
```

## What each script tests

| Script | Tests |
|---|---|
| `01_create_table.py` | namespace + table creation in Polaris via PyIceberg |
| `02_write_append.py` | `write_iceberg(mode="append")` x2, row counts verified |
| `03_read_scan.py` | `scan_iceberg`: full scan, filter pushdown, projection, `snapshot_id` time travel |
| `04_write_overwrite.py` | `write_iceberg(mode="overwrite")`, old rows replaced |
| `05_sink_lazy.py` | `sink_iceberg` streaming 1M rows, aggregation read-back |

All scripts are idempotent — rerun freely.

## Endpoints & credentials

| Thing | Value |
|---|---|
| Polaris API | http://localhost:8181 (realm `POLARIS`, client `root:s3cr3t`) |
| MinIO console | http://localhost:9001 (`minio_root` / `m1n1opwd`) |
| Catalog | `polars_demo`, base location `s3://warehouse/polars_demo` |

The client authenticates to Polaris with OAuth client credentials and reads/writes
MinIO using Polaris **vended credentials**
(`X-Iceberg-Access-Delegation: vended-credentials` header).

## Gotchas (learned the hard way)

1. **Polars' native Rust IO ignores vended credentials.** PyIceberg's FileIO
   honors the S3 endpoint/keys Polaris vends on table load, so
   `write_iceberg` (which delegates to `table.append`) just works. But
   `scan_iceberg`'s native reader and `sink_iceberg` use Polars' own
   object-store and fall back to the AWS credential chain (you'll see it
   timing out on `169.254.169.254`, the EC2 metadata endpoint). Fix: pass
   `storage_options` translated from `table.io.properties` — see
   `storage_options_from()` in `src/catalog.py`.
2. **Counts can lie about connectivity.** `scan_iceberg(...).select(pl.len())`
   succeeds even with broken S3 config because the count comes from Iceberg
   metadata statistics, not data files.
3. **Make Iceberg fields optional.** Polars exports Arrow fields as nullable;
   PyIceberg refuses to append nullable columns to `required` Iceberg fields.

## Troubleshooting

- **Credential vending fails with MinIO** — bypass vending and hit MinIO
  directly with root creds: `docker compose run --rm -e DIRECT_S3=1 client`.
  See `src/catalog.py`.
- **Inspect the catalog by hand** — grab a token and curl the management API:

  ```bash
  TOKEN=$(curl -s http://localhost:8181/api/catalog/v1/oauth/tokens \
    --user root:s3cr3t -H "Polaris-Realm: POLARIS" \
    -d grant_type=client_credentials -d scope=PRINCIPAL_ROLE:ALL | jq -r .access_token)
  curl -s -H "Authorization: Bearer $TOKEN" -H "Polaris-Realm: POLARIS" \
    http://localhost:8181/api/management/v1/catalogs | jq
  ```

- **Verify files landed** — MinIO console → `warehouse/polars_demo/` shows
  `data/` (parquet) and `metadata/` (manifests, snapshots).
