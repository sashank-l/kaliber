import boto3
from botocore.exceptions import ClientError
from app.config import settings

s3_client = boto3.client(
    "s3",
    aws_access_key_id=settings.aws_access_key_id,
    aws_secret_access_key=settings.aws_secret_access_key,
    region_name=settings.aws_region,
)


def upload_fileobj(file_obj, s3_key: str, content_type: str = "application/octet-stream") -> str:
    """Upload a file-like object to S3. Returns the S3 key."""
    s3_client.upload_fileobj(
        file_obj,
        settings.s3_bucket,
        s3_key,
        ExtraArgs={"ContentType": content_type},
    )
    return s3_key


def generate_presigned_url(s3_key: str, expires: int = 3600) -> str:
    """Generate a presigned download URL for an S3 object."""
    try:
        return s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.s3_bucket, "Key": s3_key},
            ExpiresIn=expires,
        )
    except ClientError:
        return ""


def upload_bytes(data: bytes, s3_key: str, content_type: str = "video/webm") -> str:
    """Upload raw bytes (e.g. video chunks) to S3."""
    s3_client.put_object(
        Bucket=settings.s3_bucket,
        Key=s3_key,
        Body=data,
        ContentType=content_type,
    )
    return s3_key
