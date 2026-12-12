# Write sharding documentation: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-sharding.html

from __future__ import print_function # Python 2/3 compatibility
import boto3, random, json
import argparse

from boto3.dynamodb.conditions import Key

from botocore.exceptions import ClientError

# Parse command line arguments
parser = argparse.ArgumentParser(description='Write sharding example')
parser.add_argument('--region', type=str, default='us-east-1', help='AWS region name (default: us-east-1)')
parser.add_argument('--shard-count', type=int, default=2, help='Number of write shards to use (default: 2)')
args = parser.parse_args()

# Initialize DynamoDB with the provided region
dynamodb = boto3.resource('dynamodb', region_name=args.region)

table = dynamodb.Table('ExampleTable')

# Use the provided shard count
write_shard_count = args.shard_count

items = [
    {
        "date": "2021-01-01",
        "id": "1",
        "value": "1"
    },
    {
        "date": "2021-01-01",
        "id": "2",
        "value": "1"
    },
    {
        "date": "2021-01-01",
        "id": "1",
        "value": "1"
    },
    {
        "date": "2021-01-01",
        "id": "2",
        "value": "3"
    },
    {
        "date": "2021-01-01",
        "id": "1",
        "value": "3"
    }
]
#Write sharding with randomized suffix
try:
    with table.batch_writer() as batch:
        for x in items:
            shard_id = random.randint(0, write_shard_count-1)
            pk = f'{x["date"]}.{str(shard_id)}'
            batch.put_item(
                Item = {
                    'pk': pk,
                    'sk': x['id'],
                    'value': x['value'],
                }
            )
except ClientError as e:
    print(e.response['Error']['Message'])

#Read shards with randomized suffix
allItems = []

for x in range(write_shard_count):
    pk = "2021-01-01." + str(x)
    exclusive_start_key = None
    while True:
        query_kwargs = {'KeyConditionExpression': Key('pk').eq(pk)}
        if exclusive_start_key:
            query_kwargs['ExclusiveStartKey'] = exclusive_start_key
        resp = table.query(**query_kwargs)
        allItems = allItems + resp['Items']
        exclusive_start_key = resp.get('LastEvaluatedKey')
        if not exclusive_start_key:
            break

print("Data from table with randomized write shards")
for item in allItems:
    print(json.dumps(item, indent=4, sort_keys=True))

#Write shards with calculated suffix

orders = [
    {
        "date": "2021-02-01",
        "id": "123535",
        "value": "1"
    },
    {
        "date": "2021-02-01",
        "id": "345345",
        "value": "1"
    },
    {
        "date": "2021-02-01",
        "id": "123114",
        "value": "1"
    },
    {
        "date": "2021-02-01",
        "id": "234562",
        "value": "3"
    },
    {
        "date": "2021-02-01",
        "id": "346541",
        "value": "3"
    }
]

try:
    with table.batch_writer() as batch:
        for x in orders:
            # Calculated suffix = % write shard count
            shard_id = int(x["id"]) % write_shard_count
            pk = f'{x["date"]}.{str(shard_id)}'
            batch.put_item(
                Item = {
                    'pk': pk,
                    'sk': x['id'],
                    'value': x['value'],
                }
            )
except ClientError as e:
    print(e.response['Error']['Message'])

#Read 1 shard with a calculated suffix

shard_id = int(orders[0]["id"]) % write_shard_count
pk = "2021-02-01." + str(shard_id)
allItems = []
exclusive_start_key = None
while True:
    query_kwargs = {'KeyConditionExpression': Key('pk').eq(pk)}
    if exclusive_start_key:
        query_kwargs['ExclusiveStartKey'] = exclusive_start_key
    resp = table.query(**query_kwargs)
    allItems = allItems + resp['Items']
    exclusive_start_key = resp.get('LastEvaluatedKey')
    if not exclusive_start_key:
        break
print("Data from table with calculated write shards")
print(json.dumps(allItems, indent=4, sort_keys=True))
