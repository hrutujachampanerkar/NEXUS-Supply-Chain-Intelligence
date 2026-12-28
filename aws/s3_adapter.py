"""Optional AWS S3 storage adapter with automatic local filesystem mirror.

Mirrors the exact cloud prefix structure locally when AWS credentials are absent:
- raw-data/
- processed-data/
- analytics-outputs/
- model-artifacts/
"""

from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path
from typing import List

from src.config import BASE_DIR

logger = logging.getLogger("nexus.aws_s3")

VALID_PREFIXES = ("raw-data", "processed-data", "analytics-outputs", "model-artifacts")


class NexusStorageAdapter:
    """Unified cloud/local artifact storage adapter (zero hardcoded secrets)."""

    def __init__(self) -> None:
        self.aws_enabled = os.getenv("AWS_ENABLED", "false").lower() == "true"
        self.bucket = os.getenv("AWS_S3_BUCKET", "")
        self.region = os.getenv("AWS_REGION", "us-east-1")
        self.local_root = BASE_DIR / "data" / "s3_local_mirror"
        for prefix in VALID_PREFIXES:
            (self.local_root / prefix).mkdir(parents=True, exist_ok=True)

        self._s3 = None
        if self.aws_enabled and self.bucket:
            try:
                import boto3  # type: ignore

                self._s3 = boto3.client("s3", region_name=self.region)
            except Exception as exc:
                logger.warning("boto3 unavailable or misconfigured (%s); falling back to local mirror.", exc)
                self._s3 = None

    @property
    def mode(self) -> str:
        return "AWS_S3" if self._s3 is not None else "LOCAL_MIRROR"

    def upload_file(self, local_path: Path, prefix: str, object_name: str | None = None) -> str:
        if prefix not in VALID_PREFIXES:
            raise ValueError(f"prefix must be one of {VALID_PREFIXES}")
        key = f"{prefix}/{object_name or local_path.name}"
        if self._s3 is not None:
            self._s3.upload_file(str(local_path), self.bucket, key)
            uri = f"s3://{self.bucket}/{key}"
            logger.info("Uploaded %s -> %s", local_path, uri)
            return uri

        dest = self.local_root / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local_path, dest)
        logger.info("Mirrored locally %s -> %s", local_path, dest)
        return str(dest)

    def list_objects(self, prefix: str) -> List[str]:
        if prefix not in VALID_PREFIXES:
            raise ValueError(f"prefix must be one of {VALID_PREFIXES}")
        if self._s3 is not None:
            resp = self._s3.list_objects_v2(Bucket=self.bucket, Prefix=f"{prefix}/")
            return [item["Key"] for item in resp.get("Contents", [])]
        folder = self.local_root / prefix
        return sorted(p.name for p in folder.iterdir() if p.is_file())
