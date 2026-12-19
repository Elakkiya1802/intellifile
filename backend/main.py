
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
import boto3
import os
import uuid

app = FastAPI(title="IntelliFile API")

BUCKET_NAME = "intellifile-storage-elakkiya-2026"
REGION = "ap-south-1"

s3 = boto3.client("s3", region_name=REGION)


class UploadRequest(BaseModel):
    file_name: str
    content_type: str


@app.post("/api/upload-url")
def create_upload_url(request: UploadRequest):

    filename = Path(request.file_name).name
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".csv", ".xlsx"]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format"
        )

    unique_name = f"{uuid.uuid4().hex}_{filename}"
    object_key = f"uploads/{unique_name}"

    try:
        upload_url = s3.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": object_key,
                "ContentType": request.content_type
            },
            ExpiresIn=300
        )

        return {
            "upload_url": upload_url,
            "object_key": object_key
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/status")
def check_status(key: str):

    if not key.startswith("uploads/"):
        raise HTTPException(status_code=400, detail="Invalid file key")

    filename = Path(key).name
    output_name = Path(filename).stem + ".json"
    output_key = f"processed/{output_name}"

    try:
        response = s3.get_object(
            Bucket=BUCKET_NAME,
            Key=output_key
        )

        import json
        result = json.loads(response["Body"].read().decode("utf-8"))

        return {
            "status": "COMPLETED",
            "result": result
        }

    except s3.exceptions.NoSuchKey:
        return {"status": "PROCESSING"}

    except Exception as e:
        error_code = e.response.get("Error", {}).get("Code") if hasattr(e, "response") else None

        if error_code in ["404", "NoSuchKey", "NotFound"]:
            return {"status": "PROCESSING"}

        raise HTTPException(status_code=500, detail=str(e))


# Serve the frontend
frontend_path = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/",
    StaticFiles(directory=str(frontend_path), html=True),
    name="frontend"
)
