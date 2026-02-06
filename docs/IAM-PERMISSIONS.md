# IAM Permissions

This document details the IAM permissions required by the S3 Bucket Report Generator Lambda function.

## Permissions Overview

The Lambda function requires the following permission sets:

### 1. S3 Read Access (All Buckets)

These permissions allow the function to analyze all S3 buckets in the account:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListAllBuckets",
      "Effect": "Allow",
      "Action": [
        "s3:ListAllMyBuckets",
        "s3:GetBucketLocation"
      ],
      "Resource": "*"
    },
    {
      "Sid": "ReadBucketMetadata",
      "Effect": "Allow",
      "Action": [
        "s3:GetBucketTagging",
        "s3:GetBucketVersioning",
        "s3:GetBucketEncryption",
        "s3:GetBucketPublicAccessBlock",
        "s3:GetLifecycleConfiguration",
        "s3:ListBucket"
      ],
      "Resource": "arn:aws:s3:::*"
    },
    {
      "Sid": "ListBucketContents",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:GetObjectAttributes"
      ],
      "Resource": "arn:aws:s3:::*/*"
    }
  ]
}
```

### 2. S3 Write Access (Report Bucket Only)

These permissions allow writing reports to the designated bucket:

```json
{
  "Sid": "WriteReports",
  "Effect": "Allow",
  "Action": [
    "s3:PutObject",
    "s3:GetObject"
  ],
  "Resource": "arn:aws:s3:::YOUR-REPORT-BUCKET/reports/*"
}
```

### 3. SNS Publish (Notifications)

Permission to send email notifications:

```json
{
  "Sid": "PublishNotifications",
  "Effect": "Allow",
  "Action": "sns:Publish",
  "Resource": "arn:aws:sns:REGION:ACCOUNT:YOUR-SNS-TOPIC"
}
```

### 4. CloudWatch Logs (Included via AWSLambdaBasicExecutionRole)

Standard Lambda logging permissions:
- `logs:CreateLogGroup`
- `logs:CreateLogStream`
- `logs:PutLogEvents`

## Trust Relationship

The IAM role must trust the Lambda service:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

## Security Considerations

1. **Read-Only S3 Access**: The function only reads from S3 buckets; it cannot modify or delete objects.

2. **Scoped Write Access**: Write permissions are limited to the specific report bucket and prefix.

3. **No Cross-Account Access**: The function only accesses buckets within the same AWS account.

4. **Audit Trail**: All API calls are logged to CloudWatch and can be monitored via CloudTrail.

## Restricting Access

If you want to exclude certain buckets from the report, you can:

1. **Use Resource-Based Policies**: Add a deny policy on sensitive buckets
2. **Modify the Lambda Code**: Add bucket exclusion logic
3. **Use SCPs**: If using AWS Organizations, restrict at the OU level

## Example: Excluding Sensitive Buckets

Add this to the Lambda environment variables:

```
EXCLUDED_BUCKETS=sensitive-bucket-1,sensitive-bucket-2
```

Then modify the code to skip these buckets during processing.
