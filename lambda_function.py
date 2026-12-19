
import boto3
import json
import os
import urllib.parse
from processor import process_file

s3 = boto3.client("s3")

def handler(event, context):
    results = []

    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(
            record["s3"]["object"]["key"]
        )

        # Process only uploaded files
        if not key.startswith("uploads/"):
            continue

        filename = os.path.basename(key)
        local_path = f"/tmp/{filename}"

        try:
            s3.download_file(bucket, key, local_path)

            result = process_file(local_path)

            result["file_name"] = filename
            result["status"] = "COMPLETED"

            output_key = (
                "processed/" +
                filename.rsplit(".", 1)[0] + ".json"
            )

            s3.put_object(
                Bucket=bucket,
                Key=output_key,
                Body=json.dumps(result, default=str),
                ContentType="application/json"
            )

            results.append({
                "file": filename,
                "status": "COMPLETED",
                "output": output_key
            })

        finally:
            if os.path.exists(local_path):
                os.remove(local_path)

    return {
        "statusCode": 200,
        "body": json.dumps(results)
    }
