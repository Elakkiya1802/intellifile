from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
from urllib.parse import unquote
import boto3
import json
import os
import uuid

app = FastAPI(title="IntelliFile API")

BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "intellifile-storage-elakkiya-2026")
REGION = os.getenv("AWS_REGION", "ap-south-1")

s3 = boto3.client("s3", region_name=REGION)


class UploadRequest(BaseModel):
    file_name: str
    content_type: str = "application/octet-stream"


def output_key_for_upload(upload_key: str) -> str:
    # Preserve the UUID-prefixed filename so different uploads never overwrite each other.
    filename = Path(upload_key).name
    return f"processed/{filename}.json"


def original_name_from_key(upload_key: str) -> str:
    # Upload keys are created as uploads/<uuid>_<original filename>.
    filename = Path(upload_key).name
    return filename.split("_", 1)[1] if "_" in filename else filename


@app.post("/api/upload-url")
def create_upload_url(request: UploadRequest):
    filename = Path(request.file_name).name
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".csv", ".xlsx"]:
        raise HTTPException(status_code=400, detail="Unsupported file format")

    unique_name = f"{uuid.uuid4().hex}_{filename}"
    object_key = f"uploads/{unique_name}"
    content_type = request.content_type or "application/octet-stream"

    try:
        upload_url = s3.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": object_key,
                "ContentType": content_type
            },
            ExpiresIn=300
        )
        return {
            "upload_url": upload_url,
            "object_key": object_key,
            "file_name": filename
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Could not create upload URL") from exc


@app.get("/api/status")
def check_status(key: str = Query(...)):
    if not key.startswith("uploads/") or ".." in key:
        raise HTTPException(status_code=400, detail="Invalid file key")

    result_key = output_key_for_upload(key)

    try:
        response = s3.get_object(Bucket=BUCKET_NAME, Key=result_key)
        result = json.loads(response["Body"].read().decode("utf-8"))
        status = result.get("status", "COMPLETED")
        return {"status": status, "result": result}
    except s3.exceptions.NoSuchKey:
        return {"status": "PROCESSING"}
    except Exception as exc:
        error_code = getattr(exc, "response", {}).get("Error", {}).get("Code")
        if error_code in ["404", "NoSuchKey", "NotFound"]:
            return {"status": "PROCESSING"}
        raise HTTPException(status_code=500, detail="Could not retrieve processing status") from exc


@app.get("/api/search")
def search_processed_file(file_name: str = Query(..., min_length=1)):
    """
    Search previously uploaded files by their original filename.
    If the same filename was uploaded more than once, return every match.
    """
    requested_name = Path(unquote(file_name).strip()).name
    if not requested_name:
        raise HTTPException(status_code=400, detail="Enter a filename")

    matches = []
    continuation_token = None

    try:
        while True:
            params = {"Bucket": BUCKET_NAME, "Prefix": "uploads/"}
            if continuation_token:
                params["ContinuationToken"] = continuation_token

            page = s3.list_objects_v2(**params)

            for item in page.get("Contents", []):
                upload_key = item["Key"]
                if original_name_from_key(upload_key).casefold() != requested_name.casefold():
                    continue

                result_key = output_key_for_upload(upload_key)
                try:
                    obj = s3.get_object(Bucket=BUCKET_NAME, Key=result_key)
                    result = json.loads(obj["Body"].read().decode("utf-8"))
                    matches.append({
                        "file_name": requested_name,
                        "uploaded_at": item["LastModified"].isoformat(),
                        "status": result.get("status", "COMPLETED"),
                        "result": result
                    })
                except s3.exceptions.NoSuchKey:
                    matches.append({
                        "file_name": requested_name,
                        "uploaded_at": item["LastModified"].isoformat(),
                        "status": "PROCESSING"
                    })
                except Exception as exc:
                    code = getattr(exc, "response", {}).get("Error", {}).get("Code")
                    if code in ["404", "NoSuchKey", "NotFound"]:
                        matches.append({
                            "file_name": requested_name,
                            "uploaded_at": item["LastModified"].isoformat(),
                            "status": "PROCESSING"
                        })
                    else:
                        raise

            if not page.get("IsTruncated"):
                break
            continuation_token = page.get("NextContinuationToken")

        if not matches:
            raise HTTPException(status_code=404, detail="No uploaded file found with that name")

        matches.sort(key=lambda x: x["uploaded_at"], reverse=True)
        return {"file_name": requested_name, "matches": matches}

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Could not search stored files") from exc


# Serve the frontend. This assumes the project has backend/main.py and frontend/.
frontend_path = Path(__file__).resolve().parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")
