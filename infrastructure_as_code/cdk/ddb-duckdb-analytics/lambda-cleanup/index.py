"""Custom resource handler: empty an S3 Table Bucket on stack deletion.

The zero-ETL integration creates namespaces and Iceberg tables inside
the table bucket outside of CloudFormation. DeleteTableBucket refuses
while they exist, so this handler removes them first. Create and Update
are no-ops.
"""

from concurrent.futures import ThreadPoolExecutor
import boto3

s3t = boto3.client("s3tables")


def handler(event, _context):
    if event["RequestType"] != "Delete":
        return {"PhysicalResourceId": _resource_id(event)}

    bucket_arn = event["ResourceProperties"]["TableBucketArn"]

    paginator = s3t.get_paginator("list_namespaces")
    for page in paginator.paginate(tableBucketARN=bucket_arn):
        for ns in page.get("namespaces", []):
            ns_name = ns["namespace"][0]
            table_pages = s3t.get_paginator("list_tables").paginate(
                tableBucketARN=bucket_arn, namespace=ns_name
            )
            tables = []
            for table_page in table_pages:
                for table in table_page.get("tables", []):
                    tables.append(table["name"])
            
            with ThreadPoolExecutor() as executor:
                executor.map(
                    lambda t_name: s3t.delete_table(
                        tableBucketARN=bucket_arn,
                        namespace=ns_name,
                        name=t_name,
                    ),
                    tables,
                )

    paginator = s3t.get_paginator("list_namespaces")
    namespaces = []
    for page in paginator.paginate(tableBucketARN=bucket_arn):
        for ns in page.get("namespaces", []):
            namespaces.append(ns["namespace"][0])

    with ThreadPoolExecutor() as executor:
        executor.map(
            lambda ns_name: s3t.delete_namespace(
                tableBucketARN=bucket_arn,
                namespace=ns_name,
            ),
            namespaces,
        )

    return {"PhysicalResourceId": _resource_id(event)}


def _resource_id(event):
    return event.get(
        "PhysicalResourceId",
        f"empty-{event['ResourceProperties']['TableBucketArn'].rsplit('/', 1)[-1]}",
    )
