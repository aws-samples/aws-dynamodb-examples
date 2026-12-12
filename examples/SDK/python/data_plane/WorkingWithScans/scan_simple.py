from __future__ import print_function  # Python 2/3 compatibility
import boto3
from botocore.exceptions import ClientError

# Create Client
session = boto3.session.Session()
dynamoDbClient = session.client('dynamodb')

# Table Name
table_name = 'AmazonBins'

try:
    # Use paginator to read all pages of the scan
    paginator = dynamoDbClient.get_paginator('scan')
    page_iterator = paginator.paginate(TableName=table_name)

    total_items = 0
    for page in page_iterator:
        total_items += len(page.get('Items', []))

    # Print number of items returned
    print("Items Returned: {}".format(total_items))

except ClientError as error:
    print("Something went wrong: ")
    print(error.response['ResponseMetadata'])