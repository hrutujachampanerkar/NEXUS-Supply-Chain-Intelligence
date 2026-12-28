# AWS S3 Integration (Optional)

Organized bucket prefixes:
- `raw-data/`
- `processed-data/`
- `analytics-outputs/`
- `model-artifacts/`

When `AWS_ENABLED=false` or credentials are absent, `aws/s3_adapter.py` automatically mirrors uploads into `data/s3_local_mirror/` with the identical folder layout.

### Least-Privilege IAM Policy Example
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::your-nexus-bucket",
        "arn:aws:s3:::your-nexus-bucket/raw-data/*",
        "arn:aws:s3:::your-nexus-bucket/processed-data/*",
        "arn:aws:s3:::your-nexus-bucket/analytics-outputs/*",
        "arn:aws:s3:::your-nexus-bucket/model-artifacts/*"
      ]
    }
  ]
}
```
