import json
import os

import boto3


def handler(event, context):
    # One atomic update prevents simultaneous visits from overwriting each other.
    table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    result = table.update_item(
        Key={"id": "visits"},
        UpdateExpression="ADD visits :increment",
        ExpressionAttributeValues={":increment": 1},
        ReturnValues="UPDATED_NEW",
    )
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
        "body": json.dumps({"count": int(result["Attributes"]["visits"])}),
    }