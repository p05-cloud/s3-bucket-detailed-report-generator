"""
S3 Bucket Detailed Report Generator

Generates a comprehensive Excel report of all S3 buckets in the AWS account,
including size, storage classes, lifecycle policies, versioning, and tags.

Environment Variables:
    REPORT_BUCKET: S3 bucket to store generated reports (required)
    REPORT_PREFIX: S3 prefix for report files (default: reports/)
    SNS_TOPIC_ARN: SNS topic ARN for notifications (optional)
    LOG_LEVEL: Logging level (default: INFO)
"""

import boto3
import pandas as pd
import datetime
import os
import logging
from botocore.exceptions import ClientError

# Configure logging
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
logger = logging.getLogger()
logger.setLevel(getattr(logging, LOG_LEVEL))

# Configuration from environment variables
REPORT_BUCKET = os.environ.get('REPORT_BUCKET')
REPORT_PREFIX = os.environ.get('REPORT_PREFIX', 'reports/')
SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN')

# Validate required environment variables
if not REPORT_BUCKET:
    raise ValueError("REPORT_BUCKET environment variable is required")


def format_size(size_in_bytes):
    """Convert bytes to human-readable format."""
    if size_in_bytes == 0:
        return "0 B"
    
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if size_in_bytes < 1024:
            return f"{round(size_in_bytes, 2)} {unit}"
        size_in_bytes /= 1024
    
    return f"{round(size_in_bytes, 2)} EB"


def get_bucket_region(s3_client, bucket_name):
    """Get the region of a bucket."""
    try:
        response = s3_client.get_bucket_location(Bucket=bucket_name)
        # None means us-east-1
        return response.get('LocationConstraint') or 'us-east-1'
    except ClientError as e:
        logger.warning(f"Could not get region for bucket {bucket_name}: {e}")
        return 'Unknown'


def get_lifecycle_policy_summary(s3_client, bucket_name):
    """Get simplified lifecycle policy summary."""
    try:
        lifecycle = s3_client.get_bucket_lifecycle_configuration(Bucket=bucket_name)
        summaries = []
        
        for rule in lifecycle.get('Rules', []):
            if rule.get('Status') != 'Enabled':
                continue
                
            rule_id = rule.get('ID', 'Unnamed')
            timeline = ["Standard"]
            
            # Add transitions
            transitions = rule.get('Transitions', [])
            for transition in sorted(transitions, key=lambda x: x.get('Days', 0)):
                days = transition.get('Days', 'N/A')
                storage_class = transition.get('StorageClass', 'Unknown')
                timeline.append(f"{storage_class} ({days}d)")
            
            # Add expiration
            expiration = rule.get('Expiration', {})
            if 'Days' in expiration:
                timeline.append(f"Delete ({expiration['Days']}d)")
            
            if len(timeline) > 1:
                summaries.append(f"[{rule_id}] " + " → ".join(timeline))
        
        return "\n".join(summaries) if summaries else "No active lifecycle rules"
    
    except ClientError as e:
        if e.response['Error']['Code'] == 'NoSuchLifecycleConfiguration':
            return "No lifecycle policy"
        logger.warning(f"Error getting lifecycle for {bucket_name}: {e}")
        return "Error retrieving policy"


def get_bucket_tag_value(s3_client, bucket_name, tag_key='Data Criticality'):
    """Fetch specific tag value from a bucket."""
    try:
        tags = s3_client.get_bucket_tagging(Bucket=bucket_name)
        for tag in tags.get('TagSet', []):
            if tag['Key'] == tag_key:
                return tag['Value']
        return 'Not Tagged'
    except ClientError as e:
        if e.response['Error']['Code'] == 'NoSuchTagSet':
            return 'No Tags'
        logger.warning(f"Error getting tags for {bucket_name}: {e}")
        return 'Error'


def get_versioning_status(s3_client, bucket_name):
    """Check if versioning is enabled for a bucket."""
    try:
        response = s3_client.get_bucket_versioning(Bucket=bucket_name)
        status = response.get('Status', 'Disabled')
        mfa_delete = response.get('MFADelete', 'Disabled')
        
        if status == 'Enabled' and mfa_delete == 'Enabled':
            return 'Enabled (MFA Delete)'
        return status if status else 'Disabled'
    except ClientError as e:
        logger.warning(f"Error getting versioning for {bucket_name}: {e}")
        return 'Error'


def get_bucket_encryption(s3_client, bucket_name):
    """Get bucket encryption configuration."""
    try:
        response = s3_client.get_bucket_encryption(Bucket=bucket_name)
        rules = response.get('ServerSideEncryptionConfiguration', {}).get('Rules', [])
        
        if rules:
            sse = rules[0].get('ApplyServerSideEncryptionByDefault', {})
            algorithm = sse.get('SSEAlgorithm', 'Unknown')
            kms_key = sse.get('KMSMasterKeyID', '')
            
            if algorithm == 'aws:kms':
                return f"SSE-KMS ({kms_key[:20]}...)" if len(kms_key) > 20 else f"SSE-KMS ({kms_key})"
            return algorithm.replace('AES256', 'SSE-S3')
        
        return 'Not Configured'
    except ClientError as e:
        if e.response['Error']['Code'] == 'ServerSideEncryptionConfigurationNotFoundError':
            return 'Not Configured'
        logger.warning(f"Error getting encryption for {bucket_name}: {e}")
        return 'Error'


def get_public_access_status(s3_client, bucket_name):
    """Check if bucket has public access blocked."""
    try:
        response = s3_client.get_public_access_block(Bucket=bucket_name)
        config = response.get('PublicAccessBlockConfiguration', {})
        
        all_blocked = all([
            config.get('BlockPublicAcls', False),
            config.get('IgnorePublicAcls', False),
            config.get('BlockPublicPolicy', False),
            config.get('RestrictPublicBuckets', False)
        ])
        
        return 'All Blocked' if all_blocked else 'Partially Open'
    except ClientError as e:
        if e.response['Error']['Code'] == 'NoSuchPublicAccessBlockConfiguration':
            return 'Not Configured (Potentially Public)'
        logger.warning(f"Error getting public access for {bucket_name}: {e}")
        return 'Error'


def calculate_bucket_size(s3_client, bucket_name):
    """Calculate total bucket size with pagination."""
    total_size = 0
    object_count = 0
    storage_classes = {}
    
    try:
        paginator = s3_client.get_paginator('list_objects_v2')
        
        for page in paginator.paginate(Bucket=bucket_name):
            for obj in page.get('Contents', []):
                size = obj.get('Size', 0)
                total_size += size
                object_count += 1
                
                storage_class = obj.get('StorageClass', 'STANDARD')
                storage_classes[storage_class] = storage_classes.get(storage_class, 0) + size
        
        return total_size, object_count, storage_classes
    
    except ClientError as e:
        if e.response['Error']['Code'] == 'AccessDenied':
            logger.warning(f"Access denied to bucket {bucket_name}")
            return 0, 0, {'ACCESS_DENIED': 0}
        logger.error(f"Error calculating size for {bucket_name}: {e}")
        return 0, 0, {}


def get_s3_bucket_details():
    """Generate S3 bucket inventory report."""
    s3 = boto3.client('s3')
    bucket_details = []
    
    try:
        response = s3.list_buckets()
        buckets = response.get('Buckets', [])
        total_buckets = len(buckets)
        
        logger.info(f"Found {total_buckets} buckets to process")
        
        for index, bucket in enumerate(buckets, 1):
            bucket_name = bucket['Name']
            creation_date = bucket.get('CreationDate', '')
            
            logger.info(f"Processing bucket {index}/{total_buckets}: {bucket_name}")
            
            try:
                # Get bucket region
                region = get_bucket_region(s3, bucket_name)
                
                # Calculate size with pagination
                total_size, object_count, storage_classes = calculate_bucket_size(s3, bucket_name)
                
                # Format storage classes breakdown
                if storage_classes:
                    storage_breakdown = ", ".join(
                        f"{sc}: {format_size(size)}"
                        for sc, size in sorted(storage_classes.items())
                    )
                else:
                    storage_breakdown = "Empty bucket"
                
                bucket_details.append({
                    'Bucket Name': bucket_name,
                    'Region': region,
                    'Creation Date': creation_date.strftime('%Y-%m-%d') if creation_date else 'Unknown',
                    'Total Size': format_size(total_size),
                    'Object Count': object_count,
                    'Storage Classes': storage_breakdown,
                    'Lifecycle Policy': get_lifecycle_policy_summary(s3, bucket_name),
                    'Versioning': get_versioning_status(s3, bucket_name),
                    'Encryption': get_bucket_encryption(s3, bucket_name),
                    'Public Access': get_public_access_status(s3, bucket_name),
                    'Data Criticality': get_bucket_tag_value(s3, bucket_name, 'Data Criticality'),
                    'Owner Tag': get_bucket_tag_value(s3, bucket_name, 'Owner'),
                    'Environment Tag': get_bucket_tag_value(s3, bucket_name, 'Environment')
                })
                
            except ClientError as e:
                logger.error(f"Error processing bucket {bucket_name}: {e}")
                bucket_details.append({
                    'Bucket Name': bucket_name,
                    'Region': 'Error',
                    'Creation Date': creation_date.strftime('%Y-%m-%d') if creation_date else 'Unknown',
                    'Total Size': 'Error',
                    'Object Count': 'Error',
                    'Storage Classes': 'Error',
                    'Lifecycle Policy': 'Error',
                    'Versioning': 'Error',
                    'Encryption': 'Error',
                    'Public Access': 'Error',
                    'Data Criticality': 'Error',
                    'Owner Tag': 'Error',
                    'Environment Tag': 'Error'
                })
    
    except ClientError as e:
        logger.error(f"Error listing buckets: {e}")
        raise
    
    logger.info(f"Completed processing {len(bucket_details)} buckets")
    return bucket_details


def save_report_to_s3(data):
    """Save report to S3 as Excel file."""
    if not data:
        logger.warning("No data to save!")
        return None
    
    df = pd.DataFrame(data)
    timestamp = datetime.datetime.utcnow().strftime('%Y-%m-%d_%H-%M-%S')
    file_name = f"S3_Bucket_Report_{timestamp}.xlsx"
    file_path = f"/tmp/{file_name}"
    s3_key = f"{REPORT_PREFIX}{file_name}"
    
    # Create Excel with formatting
    with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='S3 Bucket Report')
        
        # Auto-adjust column widths
        worksheet = writer.sheets['S3 Bucket Report']
        for idx, col in enumerate(df.columns):
            max_length = max(
                df[col].astype(str).map(len).max(),
                len(col)
            ) + 2
            worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 50)
    
    # Upload to S3
    s3 = boto3.client('s3')
    s3.upload_file(
        file_path,
        REPORT_BUCKET,
        s3_key,
        ExtraArgs={'ContentType': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}
    )
    
    report_url = f"s3://{REPORT_BUCKET}/{s3_key}"
    logger.info(f"Report saved to {report_url}")
    
    return {
        'bucket': REPORT_BUCKET,
        'key': s3_key,
        'url': report_url,
        'file_name': file_name
    }


def send_notification(report_info, bucket_count, execution_time):
    """Send SNS notification with report details."""
    if not SNS_TOPIC_ARN:
        logger.info("SNS_TOPIC_ARN not configured, skipping notification")
        return
    
    sns = boto3.client('sns')
    
    # Generate presigned URL for email (valid for 7 days)
    s3 = boto3.client('s3')
    try:
        presigned_url = s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': report_info['bucket'], 'Key': report_info['key']},
            ExpiresIn=604800  # 7 days
        )
    except ClientError:
        presigned_url = "Unable to generate download link"
    
    subject = f"S3 Bucket Report Generated - {bucket_count} Buckets"
    
    message = f"""
S3 Bucket Detailed Report Generated Successfully
================================================

Report Summary:
- Buckets Analyzed: {bucket_count}
- Execution Time: {execution_time:.2f} seconds
- Generated At: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC

Report Location:
- S3 Path: {report_info['url']}
- File Name: {report_info['file_name']}

Download Link (valid for 7 days):
{presigned_url}

---
This report was automatically generated by the S3 Bucket Report Generator Lambda function.
"""
    
    try:
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject,
            Message=message
        )
        logger.info(f"Notification sent to {SNS_TOPIC_ARN}")
    except ClientError as e:
        logger.error(f"Failed to send notification: {e}")


def lambda_handler(event, context):
    """Lambda entry point."""
    import time
    start_time = time.time()
    
    logger.info("Starting S3 bucket inventory report generation...")
    logger.info(f"Report will be saved to s3://{REPORT_BUCKET}/{REPORT_PREFIX}")
    
    try:
        # Generate report data
        data = get_s3_bucket_details()
        
        if not data:
            logger.error("No bucket data was collected")
            return {
                "statusCode": 500,
                "body": "No data was generated for the report"
            }
        
        # Save report to S3
        report_info = save_report_to_s3(data)
        
        execution_time = time.time() - start_time
        
        # Send notification
        send_notification(report_info, len(data), execution_time)
        
        return {
            "statusCode": 200,
            "body": {
                "message": f"S3 Bucket Report Generated Successfully",
                "buckets_analyzed": len(data),
                "report_location": report_info['url'],
                "execution_time_seconds": round(execution_time, 2)
            }
        }
    
    except Exception as e:
        logger.exception(f"Failed to generate report: {e}")
        return {
            "statusCode": 500,
            "body": f"Error generating report: {str(e)}"
        }
