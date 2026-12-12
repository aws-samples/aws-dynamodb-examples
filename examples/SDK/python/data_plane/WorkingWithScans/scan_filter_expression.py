from __future__ import print_function  # Python 2/3 compatibility
import boto3
from botocore.exceptions import ClientError

# Create Client
session = boto3.session.Session()
dynamoDbClient = session.client('dynamodb')

# Table Name
table_name = 'AmazonBins'

try:
    # Scan all pages of data
    paginator = dynamoDbClient.get_paginator('scan')
    page_iterator = paginator.paginate(
        TableName=table_name, 
        FilterExpression='begins_with(#a, :r)',
        ExpressionAttributeValues={
            ':r': {
                'S': '159240'
                }
        },
        ExpressionAttributeNames={
            '#a': 'asin',
        }
    )

    items = []
    for page in page_iterator:
        items.extend(page.get('Items', []))

    # Print number of items returned
    print("Items Returned: {}".format(len(items)))

    # Show first item in list if available
    if items:
        print(items[0])

except ClientError as error:
    print("Something went wrong: ")
    print(error.response['ResponseMetadata'])