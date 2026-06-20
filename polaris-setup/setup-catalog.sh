#!/bin/sh
# Bootstrap a Polaris catalog backed by MinIO so Polars/PyIceberg clients can use it.
# Runs inside the polaris-setup container (alpine/curl + jq).
set -e

apk add --no-cache jq >/dev/null

POLARIS_URL="http://polaris:8181"
REALM="${POLARIS_REALM:-POLARIS}"
CATALOG="${CATALOG_NAME:-polars_demo}"
LOCATION="${STORAGE_LOCATION:-s3://warehouse/polars_demo}"

echo "Obtaining OAuth token from Polaris..."
TOKEN=$(curl --fail-with-body -s \
  "${POLARIS_URL}/api/catalog/v1/oauth/tokens" \
  --user "${CLIENT_ID}:${CLIENT_SECRET}" \
  -H "Polaris-Realm: ${REALM}" \
  -d grant_type=client_credentials \
  -d scope=PRINCIPAL_ROLE:ALL | jq -r .access_token)

if [ -z "$TOKEN" ] || [ "$TOKEN" = "null" ]; then
  echo "Failed to obtain access token."
  exit 1
fi

echo "Creating catalog '${CATALOG}' at ${LOCATION}..."
HTTP_CODE=$(curl -s -o /tmp/create-catalog.out -w "%{http_code}" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Polaris-Realm: ${REALM}" \
  -H "Content-Type: application/json" \
  "${POLARIS_URL}/api/management/v1/catalogs" \
  -d '{
    "catalog": {
      "name": "'"${CATALOG}"'",
      "type": "INTERNAL",
      "readOnly": false,
      "properties": {
        "default-base-location": "'"${LOCATION}"'"
      },
      "storageConfigInfo": {
        "storageType": "S3",
        "allowedLocations": ["'"${LOCATION}"'"],
        "endpoint": "http://minio:9000",
        "endpointInternal": "http://minio:9000",
        "pathStyleAccess": true,
        "region": "us-west-2"
      }
    }
  }')

# 409 = catalog already exists from a previous run; that is fine.
if [ "$HTTP_CODE" != "201" ] && [ "$HTTP_CODE" != "204" ] && [ "$HTTP_CODE" != "409" ]; then
  echo "Catalog creation failed (HTTP ${HTTP_CODE}):"
  cat /tmp/create-catalog.out
  exit 1
fi
echo "Catalog create returned HTTP ${HTTP_CODE}."

echo "Granting CATALOG_MANAGE_CONTENT to catalog_admin role..."
curl --fail-with-body -s \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Polaris-Realm: ${REALM}" \
  -H "Content-Type: application/json" \
  -X PUT \
  "${POLARIS_URL}/api/management/v1/catalogs/${CATALOG}/catalog-roles/catalog_admin/grants" \
  -d '{"type": "catalog", "privilege": "CATALOG_MANAGE_CONTENT"}'

echo "Polaris catalog setup complete."
