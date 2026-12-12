from __future__ import print_function  # Python 2/3 compatibility
import boto3
import json
import decimal
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError


# Helper class to convert a DynamoDB item to JSON.
class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, decimal.Decimal):
            return str(o)
        return super(DecimalEncoder, self).default(o)


dynamodb = boto3.resource('dynamodb', region_name='us-west-2')

table = dynamodb.Table('Music')

try:
    items = []
    kwargs = {
        'KeyConditionExpression': Key('Artist').eq('Michael Jackson'),
        'FilterExpression': Attr('Year').eq(2012)
    }
    
    while True:
        response = table.query(**kwargs)
        items.extend(response.get('Items', []))
        
        exclusive_start_key = response.get('LastEvaluatedKey')
        if not exclusive_start_key:
            break
        kwargs['ExclusiveStartKey'] = exclusive_start_key
        
    print('Query response:', json.dumps({'Items': items, 'Count': len(items)}, indent=4, cls=DecimalEncoder))
except ClientError as e:
    print(e.response['Error']['Message'])
