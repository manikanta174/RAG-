import os
import io
import hashlib
import time
from abc import ABC, abstractmethod
from typing import Tuple, Optional
from fastapi import UploadFile, HTTPException, status
from app.core.config import settings

# Magic byte signatures
MAGIC_BYTES = {
    "pdf": b"%PDF-",
    "png": b"\x89PNG\r\n\x1a\n",
    "jpg": b"\xff\xd8\xff",
    "jpeg": b"\xff\xd8\xff"
}

def validate_magic_bytes(file_bytes: bytes, filename: str) -> Tuple[bool, str]:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in MAGIC_BYTES:
        return False, f"Unsupported file extension .{ext}. Allowed: PDF, PNG, JPG, JPEG"
    
    expected_magic = MAGIC_BYTES[ext]
    if not file_bytes.startswith(expected_magic):
        return False, f"File content does not match expected {ext.upper()} format (magic bytes mismatch)."
    return True, ext

def scan_for_viruses(file_bytes: bytes, filename: str) -> Tuple[bool, str]:
    """ClamAV virus scan hook stub. Can be hooked to clamd via clamdscan."""
    # Check for known EICAR test signature
    if b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*" in file_bytes:
        return False, "INFECTED: EICAR test virus signature detected"
    return True, "CLEAN"

class FileStorage(ABC):
    @abstractmethod
    def save_file(self, content: bytes, storage_key: str) -> str:
        """Store file content and return storage locator."""
        pass

    @abstractmethod
    def read_file(self, storage_key: str) -> bytes:
        """Read file content by storage key."""
        pass

    @abstractmethod
    def delete_file(self, storage_key: str) -> bool:
        """Delete file by storage key."""
        pass

    @abstractmethod
    def generate_signed_url(self, storage_key: str, expires_seconds: int = 900) -> str:
        """Generate a short-lived download URL."""
        pass

class LocalDiskFileStorage(FileStorage):
    def __init__(self, base_dir: str = settings.LOCAL_STORAGE_DIR):
        self.base_dir = os.path.abspath(base_dir)
        os.makedirs(self.base_dir, exist_ok=True)

    def _get_path(self, storage_key: str) -> str:
        clean_key = storage_key.replace("/", os.sep).replace("\\", os.sep)
        full_path = os.path.join(self.base_dir, clean_key)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        return full_path

    def save_file(self, content: bytes, storage_key: str) -> str:
        file_path = self._get_path(storage_key)
        with open(file_path, "wb") as f:
            f.write(content)
        return storage_key

    def read_file(self, storage_key: str) -> bytes:
        file_path = self._get_path(storage_key)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Storage key {storage_key} not found on local disk")
        with open(file_path, "rb") as f:
            return f.read()

    def delete_file(self, storage_key: str) -> bool:
        file_path = self._get_path(storage_key)
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False

    def generate_signed_url(self, storage_key: str, expires_seconds: int = 900) -> str:
        # Generates a local authenticated endpoint URL with expiry token
        token = hashlib.sha256(f"{storage_key}:{settings.SECRET_KEY}:{int(time.time()) // expires_seconds}".encode()).hexdigest()[:16]
        return f"/api/v1/documents/download/{storage_key}?token={token}"

class S3MinIOFileStorage(FileStorage):
    def __init__(self):
        try:
            import boto3
            self.s3 = boto3.client(
                "s3",
                endpoint_url=settings.S3_ENDPOINT,
                aws_access_key_id=settings.S3_ACCESS_KEY,
                aws_secret_access_key=settings.S3_SECRET_KEY,
                region_name=settings.S3_REGION
            )
            self.bucket = settings.S3_BUCKET
            # Ensure bucket exists
            try:
                self.s3.head_bucket(Bucket=self.bucket)
            except Exception:
                try:
                    self.s3.create_bucket(Bucket=self.bucket)
                except Exception:
                    pass
        except Exception:
            self.s3 = None

    def save_file(self, content: bytes, storage_key: str) -> str:
        if not self.s3:
            # Fallback to local
            return LocalDiskFileStorage().save_file(content, storage_key)
        self.s3.put_object(Bucket=self.bucket, Key=storage_key, Body=content)
        return storage_key

    def read_file(self, storage_key: str) -> bytes:
        if not self.s3:
            return LocalDiskFileStorage().read_file(storage_key)
        response = self.s3.get_object(Bucket=self.bucket, Key=storage_key)
        return response["Body"].read()

    def delete_file(self, storage_key: str) -> bool:
        if not self.s3:
            return LocalDiskFileStorage().delete_file(storage_key)
        self.s3.delete_object(Bucket=self.bucket, Key=storage_key)
        return True

    def generate_signed_url(self, storage_key: str, expires_seconds: int = 900) -> str:
        if not self.s3:
            return LocalDiskFileStorage().generate_signed_url(storage_key, expires_seconds)
        try:
            return self.s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": storage_key},
                ExpiresIn=expires_seconds
            )
        except Exception:
            return LocalDiskFileStorage().generate_signed_url(storage_key, expires_seconds)

def get_file_storage() -> FileStorage:
    if settings.FILE_STORAGE_PROVIDER in ("s3", "minio"):
        try:
            return S3MinIOFileStorage()
        except Exception:
            return LocalDiskFileStorage()
    return LocalDiskFileStorage()
