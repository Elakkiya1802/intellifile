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
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        # Ignore processed outputs and any other S3 prefixes.
        if not key.startswith("uploads/"):
            continue

        filename = os.path.basename(key)
        local_path = f"/tmp/{context.aws_request_id}_{filename}" if context else f"/tmp/{filename}"
        output_key = f"processed/{filename}.json"

        try:
            s3.download_file(bucket, key, local_path)

            result = process_file(local_path)
            result["file_name"] = filename.split("_", 1)[1] if "_" in filename else filename
            result["stored_file_name"] = filename
            result["status"] = "COMPLETED"

            s3.put_object(
                Bucket=bucket,
                Key=output_key,
                Body=json.dumps(result, default=str, ensure_ascii=False).encode("utf-8"),
                ContentType="application/json"
            )

            results.append({
                "file": result["file_name"],
                "status": "COMPLETED",
                "output": output_key
            })

        except Exception as exc:
            # Save a failure record so the frontend does not poll forever.
            failure = {
                "file_name": filename.split("_", 1)[1] if "_" in filename else filename,
                "stored_file_name": filename,
                "status": "FAILED",
                "message": str(exc)
            }
            try:
                s3.put_object(
                    Bucket=bucket,
                    Key=output_key,
                    Body=json.dumps(failure, ensure_ascii=False).encode("utf-8"),
                    ContentType="application/json"
                )
            except Exception as write_exc:
                print(f"Could not write failure result for {key}: {write_exc}")

            results.append({
                "file": filename,
                "status": "FAILED",
                "message": str(exc)
            })

        finally:
            if os.path.exists(local_path):
                os.remove(local_path)

    return {
        "statusCode": 200,
        "body": json.dumps(results)
    }
