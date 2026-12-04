import os
from io import BytesIO

from flask import current_app, send_file, send_from_directory


def s3_client():
    import boto3
    return boto3.client("s3", endpoint_url=current_app.config.get("S3_ENDPOINT_URL"), region_name=current_app.config["S3_REGION"])


def save_file(file, key):
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0)
    if current_app.config["STORAGE_BACKEND"] == "s3":
        s3_client().put_object(Bucket=current_app.config["S3_BUCKET"], Key=key, Body=file.stream, ContentType=file.mimetype or "application/octet-stream")
    else:
        folder = current_app.config["UPLOAD_FOLDER"]
        os.makedirs(folder, exist_ok=True)
        file.save(os.path.join(folder, key))
    return size


def download_file(attachment):
    if current_app.config["STORAGE_BACKEND"] == "local":
        return send_from_directory(current_app.config["UPLOAD_FOLDER"], attachment.storage_name, download_name=attachment.filename, as_attachment=True)
    result = s3_client().get_object(Bucket=current_app.config["S3_BUCKET"], Key=attachment.storage_name)
    try:
        data = result["Body"].read()
    finally:
        result["Body"].close()
    return send_file(BytesIO(data), mimetype=attachment.content_type, download_name=attachment.filename, as_attachment=True)
