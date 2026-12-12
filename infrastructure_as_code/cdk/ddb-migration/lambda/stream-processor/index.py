import json
import boto3
import os
import hashlib
from datetime import datetime
from botocore.exceptions import ClientError
import logging

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

sqs = boto3.client("sqs")

QUEUE_URL = os.environ["SQS_FIFO_QUEUE_URL"]
DLQ_URL = os.environ["SQS_DLQ_URL"]

MAX_RETRIES = 3
MAX_DLQ_RETRIES = 3


def send_batch_to_queue(queue_url, messages, max_retries, is_dlq=False):
    entries = []
    for idx, msg in enumerate(messages):
        body = json.dumps({
            "original_message": msg,
            "error": "Failed to send to FIFO queue after multiple retries",
        }) if is_dlq else msg["MessageBody"]
        
        entry = {
            "Id": str(idx),
            "MessageBody": body,
        }
        if not is_dlq:
            entry["MessageDeduplicationId"] = msg["MessageDeduplicationId"]
            entry["MessageGroupId"] = msg["MessageGroupId"]
        entries.append((msg, entry))

    succeeded = []
    failed_entries = entries

    for start in range(0, len(entries), 10):
        batch_slice = entries[start:start + 10]
        batch_entries = [e[1] for e in batch_slice]
        batch_msg_map = {e[1]["Id"]: e[0] for e in batch_slice}

        retry_count = 0
        current_batch_entries = batch_entries
        while retry_count < max_retries and current_batch_entries:
            try:
                logger.info(f"Attempting to send batch of {len(current_batch_entries)} messages to queue: {queue_url}")
                response = sqs.send_message_batch(
                    QueueUrl=queue_url,
                    Entries=current_batch_entries
                )
                
                for succ in response.get("Successful", []):
                    succeeded.append(batch_msg_map[succ["Id"]])
                
                failed_in_batch = response.get("Failed", [])
                if failed_in_batch:
                    failed_ids = {f["Id"] for f in failed_in_batch}
                    current_batch_entries = [e for e in current_batch_entries if e["Id"] in failed_ids]
                    retry_count += 1
                else:
                    current_batch_entries = []
            except ClientError as e:
                retry_count += 1
                logger.warning(
                    f"Failed to send batch to queue. Attempt {retry_count} of {max_retries}. Error: {str(e)}"
                )

        if current_batch_entries:
            logger.error(f"Failed to send {len(current_batch_entries)} messages to queue {queue_url} after {max_retries} attempts")

    return succeeded


def handler(event, context):
    logger.info(f"Received event: {json.dumps(event)}")

    fifo_messages_to_send = []
    message_metadata = {}

    for record in event["Records"]:
        if record["eventName"] in ["INSERT", "MODIFY", "DELETE"]:
            item = {
                k: list(v.values())[0]
                for k, v in record["dynamodb"]
                .get("NewImage" if record["eventName"] != "DELETE" else "OldImage", {})
                .items()
            }
            timestamp = record["dynamodb"]["ApproximateCreationDateTime"]

            message_id = generate_unique_id(item, timestamp)

            message = {
                "id": message_id,
                "data": item,
                "event_type": record["eventName"],
                "timestamp": datetime.fromtimestamp(timestamp).isoformat(),
            }

            fifo_message = {
                "MessageBody": json.dumps(message),
                "MessageDeduplicationId": message_id,
                "MessageGroupId": item.get("pk", "default"),
            }

            fifo_messages_to_send.append(fifo_message)
            message_metadata[message_id] = fifo_message

    successful_fifo = send_batch_to_queue(QUEUE_URL, fifo_messages_to_send, MAX_RETRIES, is_dlq=False)
    successful_fifo_ids = {generate_unique_id(json.loads(m["MessageBody"])["data"], datetime.fromisoformat(json.loads(m["MessageBody"])["timestamp"]).timestamp()) for m in successful_fifo}

    for m in fifo_messages_to_send:
        msg_data = json.loads(m["MessageBody"])
        message_id = msg_data["id"]
        if m in successful_fifo:
            logger.info(f"Successfully sent message {message_id} to FIFO queue")
        else:
            logger.error(
                f"Failed to send message {message_id} to FIFO queue. Attempting to send to DLQ."
            )

    failed_fifo = [m for m in fifo_messages_to_send if m not in successful_fifo]
    if failed_fifo:
        successful_dlq = send_batch_to_queue(DLQ_URL, failed_fifo, MAX_DLQ_RETRIES, is_dlq=True)
        for m in failed_fifo:
            msg_data = json.loads(m["MessageBody"])
            message_id = msg_data["id"]
            if m in successful_dlq:
                logger.info(f"Successfully sent message {message_id} to DLQ")
            else:
                logger.error(
                    f"Failed to send message {message_id} to both FIFO queue and DLQ"
                )


def generate_unique_id(item, timestamp):
    unique_string = json.dumps(item, sort_keys=True) + str(timestamp)
    return hashlib.md5(unique_string.encode()).hexdigest()
