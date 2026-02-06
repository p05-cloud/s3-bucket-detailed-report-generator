# S3 Bucket Detailed Report Generator

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![AWS SAM](https://img.shields.io/badge/AWS-SAM-orange)](https://aws.amazon.com/serverless/sam/)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org/)

A serverless Lambda function that generates comprehensive Excel reports of all S3 buckets in your AWS account, including storage analysis, lifecycle policies, security configurations, and tagging.

## 📊 Sample Report Output

| Bucket Name | Region | Total Size | Object Count | Storage Classes | Lifecycle Policy | Versioning | Encryption | Public Access | Data Criticality |
|-------------|--------|------------|--------------|-----------------|------------------|------------|------------|---------------|------------------|
| app-logs-prod | us-east-1 | 125.5 GB | 45,230 | STANDARD: 50GB, GLACIER: 75.5GB | Standard → Glacier (90d) → Delete (365d) | Enabled | SSE-S3 | All Blocked | High |
| static-assets | us-west-2 | 2.3 GB | 1,542 | STANDARD: 2.3GB | No active lifecycle rules | Disabled | SSE-KMS | All Blocked | Medium |

## ✨ Features

- **Comprehensive Analysis**: Size, object count, storage class breakdown per bucket
- **Security Audit**: Encryption status, public access blocks, versioning
- **Lifecycle Review**: Human-readable lifecycle policy summaries
- **Tag Collection**: Data criticality, owner, environment tags
- **Scheduled Execution**: Daily, weekly, or monthly via EventBridge
- **Email Notifications**: SNS alerts with presigned download links
- **Excel Output**: Professional, formatted XLSX reports
- **Pagination Support**: Handles buckets with millions of objects

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   EventBridge   │────▶│     Lambda      │────▶│   S3 Bucket     │
│   (Schedule)    │     │   (Generator)   │     │   (Reports)     │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                                 ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │   SNS Topic     │────▶│   Email         │
                        │ (Notification)  │     │  (with link)    │
                        └─────────────────┘     └─────────────────┘
```

## 📁 Repository Structure

```
s3-bucket-detailed-report-generator/
├── template.yaml              # SAM/CloudFormation template
├── src/
│   └── lambda_function.py     # Main Lambda code
├── layers/
│   └── pandas/
│       └── requirements.txt   # Layer dependencies
├── parameters/
│   ├── dev.json               # Dev environment config
│   └── prod.json              # Prod environment config
├── scripts/
│   ├── deploy.sh              # Deploy script
│   ├── invoke.sh              # Manual invocation
│   └── cleanup.sh             # Stack deletion
├── docs/
│   ├── SAMPLE-REPORT.md       # Example report
│   └── IAM-PERMISSIONS.md     # IAM requirements
├── tests/
│   └── test_lambda.py         # Unit tests
├── requirements.txt           # Dev dependencies
├── Makefile
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- AWS CLI configured
- [SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) installed
- Docker (for SAM build)
- Python 3.11+

### 1. Clone & Initialize

```bash
git clone https://github.com/p05-cloud/s3-bucket-detailed-report-generator.git
cd s3-bucket-detailed-report-generator
make init
```

### 2. Configure Parameters

Edit `parameters/dev.json`:

```json
{
  "Parameters": {
    "ReportBucketName": "my-company-s3-reports",
    "NotificationEmail": "team@example.com",
    "ScheduleExpression": "cron(0 0 ? * SUN *)"
  }
}
```

### 3. Deploy

```bash
# Deploy to dev
make deploy ENV=dev

# Or deploy to prod
make deploy-prod
```

### 4. Verify

```bash
# Check stack status
make status

# Manually trigger a report
make invoke
```

## ⏰ Schedule Options

| Schedule | Cron Expression | Description |
|----------|-----------------|-------------|
| Daily | `cron(0 0 * * ? *)` | Every day at midnight UTC |
| Weekly | `cron(0 0 ? * SUN *)` | Every Sunday at midnight UTC |
| Monthly | `cron(0 0 1 * ? *)` | 1st of each month at midnight UTC |
| Bi-weekly | `cron(0 0 ? * SUN#1,SUN#3 *)` | 1st and 3rd Sunday |
| Custom | `rate(6 hours)` | Every 6 hours |

## 📋 Parameters Reference

| Parameter | Default | Description |
|-----------|---------|-------------|
| `ReportBucketName` | *Required* | S3 bucket for storing reports |
| `ReportPrefix` | `reports/` | Folder prefix in bucket |
| `CreateReportBucket` | `true` | Create bucket if doesn't exist |
| `ScheduleExpression` | Weekly Sunday | EventBridge schedule |
| `EnableSchedule` | `true` | Enable/disable scheduled runs |
| `NotificationEmail` | *Required* | Email for notifications |
| `EnableNotifications` | `true` | Enable/disable email alerts |
| `MemorySize` | `512` | Lambda memory (256-3072 MB) |
| `Timeout` | `300` | Lambda timeout (60-900 sec) |
| `LogLevel` | `INFO` | Logging verbosity |

## 🔧 Memory & Timeout Guidance

| Account Size | Buckets | Recommended Memory | Timeout |
|--------------|---------|-------------------|---------|
| Small | < 50 | 256 MB | 120s |
| Medium | 50-200 | 512 MB | 300s |
| Large | 200-500 | 1024 MB | 600s |
| Very Large | 500+ | 2048 MB | 900s |

## 🛠️ Make Commands

```bash
make help           # Show all commands
make init           # Install dependencies
make validate       # Validate SAM template
make build          # Build application
make deploy         # Deploy stack
make invoke         # Manually run report
make logs           # Tail Lambda logs
make delete         # Delete stack
make clean          # Clean build artifacts
make test           # Run unit tests
```

## 📧 Email Notification Sample

```
Subject: S3 Bucket Report Generated - 47 Buckets

S3 Bucket Detailed Report Generated Successfully
================================================

Report Summary:
- Buckets Analyzed: 47
- Execution Time: 45.23 seconds
- Generated At: 2025-01-20 00:00:15 UTC

Report Location:
- S3 Path: s3://my-reports/reports/S3_Bucket_Report_2025-01-20_00-00-15.xlsx

Download Link (valid for 7 days):
https://my-reports.s3.amazonaws.com/reports/S3_Bucket_Report_2025-01-20...
```

## 🔒 IAM Permissions

The Lambda function requires read access to all S3 buckets for analysis. See [docs/IAM-PERMISSIONS.md](docs/IAM-PERMISSIONS.md) for the complete policy.

**Key permissions:**
- `s3:ListAllMyBuckets` - List all buckets
- `s3:GetBucket*` - Read bucket configurations
- `s3:ListBucket` - List bucket contents
- `sns:Publish` - Send notifications

## 📊 Report Columns

| Column | Description |
|--------|-------------|
| Bucket Name | S3 bucket name |
| Region | AWS region |
| Creation Date | When bucket was created |
| Total Size | Human-readable total size |
| Object Count | Number of objects |
| Storage Classes | Breakdown by storage class |
| Lifecycle Policy | Simplified policy summary |
| Versioning | Enabled/Disabled/MFA Delete |
| Encryption | SSE-S3/SSE-KMS/Not Configured |
| Public Access | All Blocked/Partially Open |
| Data Criticality | From bucket tag |
| Owner Tag | From bucket tag |
| Environment Tag | From bucket tag |

## 🤝 Contributing

1. Fork the repo
2. Create feature branch
3. Run tests: `make test`
4. Run linting: `make lint`
5. Submit PR

## 📝 License

MIT License - see [LICENSE](LICENSE)

## 👤 Author

**p05-cloud** - [@p05-cloud](https://github.com/p05-cloud)

---

⭐ Star this repo if it helped you!
