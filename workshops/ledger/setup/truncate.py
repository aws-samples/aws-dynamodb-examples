import boto3
from botocore.config import Config
import sys

my_config = Config(
region_name='us-east-1',
    retries={
    'max_attempts': 10,
    'mode': 'standard'
    }
)

# Initialize the DynamoDB client
dynamodb = boto3.client('dynamodb', config=my_config)

TABLE_NAME = 'journal'  #  or pass in as arg1

if len(sys.argv) > 1:
    TABLE_NAME = sys.argv[1]

print('TABLE_NAME : ', TABLE_NAME)

PARTITION_KEY = 'AccountID'  
SORT_KEY = 'Event'      
if TABLE_NAME == 'counter':
    SORT_KEY = 'SK'  


if len(sys.argv) > 1:
    TABLE_NAME = sys.argv[1]


def delete_all_items():
    # Scan the table to retrieve all items
    
    response = dynamodb.scan(TableName=TABLE_NAME)

    items = response.get('Items', [])

    def delete_batch(batch_items):
        if not batch_items:
            return
        for start in range(0, len(batch_items), 25):
            chunk = batch_items[start:start + 25]
            request_items = {
                TABLE_NAME: [
                    {
                        'DeleteRequest': {
                            'Key': {
                                PARTITION_KEY: item[PARTITION_KEY],
                                SORT_KEY: item[SORT_KEY]
                            }
                        }
                    }
                    for item in chunk
                ]
            }
            while request_items:
                resp = dynamodb.batch_write_item(RequestItems=request_items)
                request_items = resp.get('UnprocessedItems')

    # Loop through and delete each item
    batch_buffer = []
    for item in items:
        pk_value = item[PARTITION_KEY]
        sk_value = item[SORT_KEY]
        
        print(f"Deleting item with {PARTITION_KEY}: {pk_value['S']}, {SORT_KEY}: {sk_value['S']}")
        batch_buffer.append(item)
    delete_batch(batch_buffer)
    
    # Handle pagination if the table has more than 1MB of data
    while 'LastEvaluatedKey' in response:
        response = dynamodb.scan(ExclusiveStartKey=response['LastEvaluatedKey'], TableName=TABLE_NAME)
        items = response.get('Items', [])
        
        batch_buffer = []
        for item in items:
            pk_value = item[PARTITION_KEY]
            sk_value = item[SORT_KEY]
            
            print(f"Deleting item with {PARTITION_KEY}: {pk_value['S']}, {SORT_KEY}: {sk_value['S']}")
            batch_buffer.append(item)
        delete_batch(batch_buffer)

if __name__ == "__main__":
    delete_all_items()
