# Sample Report Output

This document shows an example of the S3 Bucket Detailed Report output.

## Report Columns

| Column | Description | Example |
|--------|-------------|---------|
| Bucket Name | S3 bucket name | `app-logs-production` |
| Region | AWS region where bucket is located | `us-east-1` |
| Creation Date | Date bucket was created | `2023-05-15` |
| Total Size | Human-readable total size | `125.5 GB` |
| Object Count | Number of objects (current versions only) | `45,230` |
| Storage Classes | Breakdown of storage by class | `STANDARD: 50GB, GLACIER: 75.5GB` |
| Lifecycle Policy | Simplified lifecycle rules | `Standard → Glacier (90d) → Delete (365d)` |
| Versioning | Versioning status | `Enabled` / `Disabled` / `Enabled (MFA Delete)` |
| Encryption | Server-side encryption | `SSE-S3` / `SSE-KMS (alias/key)` / `Not Configured` |
| Public Access | Public access block status | `All Blocked` / `Partially Open` / `Not Configured` |
| Data Criticality | Value of "Data Criticality" tag | `High` / `Medium` / `Low` / `Not Tagged` |
| Owner Tag | Value of "Owner" tag | `platform-team` / `Not Tagged` |
| Environment Tag | Value of "Environment" tag | `production` / `staging` / `Not Tagged` |

## Sample Data

### Example 1: Production Application Logs

| Field | Value |
|-------|-------|
| Bucket Name | `myapp-logs-production` |
| Region | `us-east-1` |
| Creation Date | `2023-05-15` |
| Total Size | `125.5 GB` |
| Object Count | `45,230` |
| Storage Classes | `STANDARD: 50 GB, STANDARD_IA: 25 GB, GLACIER: 50.5 GB` |
| Lifecycle Policy | `[LogsLifecycle] Standard → STANDARD_IA (30d) → GLACIER (90d) → Delete (365d)` |
| Versioning | `Enabled` |
| Encryption | `SSE-S3` |
| Public Access | `All Blocked` |
| Data Criticality | `High` |
| Owner Tag | `platform-team` |
| Environment Tag | `production` |

### Example 2: Static Website Assets

| Field | Value |
|-------|-------|
| Bucket Name | `myapp-static-assets` |
| Region | `us-west-2` |
| Creation Date | `2024-01-10` |
| Total Size | `2.3 GB` |
| Object Count | `1,542` |
| Storage Classes | `STANDARD: 2.3 GB` |
| Lifecycle Policy | `No active lifecycle rules` |
| Versioning | `Disabled` |
| Encryption | `SSE-KMS (alias/static-assets-key)` |
| Public Access | `Partially Open` |
| Data Criticality | `Low` |
| Owner Tag | `frontend-team` |
| Environment Tag | `production` |

### Example 3: Backup Bucket with Complex Lifecycle

| Field | Value |
|-------|-------|
| Bucket Name | `enterprise-backups` |
| Region | `eu-west-1` |
| Creation Date | `2022-03-20` |
| Total Size | `1.2 TB` |
| Object Count | `8,456` |
| Storage Classes | `STANDARD: 100 GB, GLACIER: 500 GB, DEEP_ARCHIVE: 600 GB` |
| Lifecycle Policy | `[DatabaseBackups] Standard → GLACIER (7d) → DEEP_ARCHIVE (30d)`<br>`[ConfigBackups] Standard → GLACIER (30d) → Delete (730d)` |
| Versioning | `Enabled (MFA Delete)` |
| Encryption | `SSE-KMS (arn:aws:kms:eu-west-1:123456789:key/abc...)` |
| Public Access | `All Blocked` |
| Data Criticality | `Critical` |
| Owner Tag | `infrastructure` |
| Environment Tag | `production` |

## Lifecycle Policy Format

The lifecycle policy column uses a simplified format:

```
[RuleName] StorageClass1 → StorageClass2 (days) → StorageClass3 (days) → Delete (days)
```

Examples:
- `Standard → GLACIER (90d)` - Move to Glacier after 90 days
- `Standard → STANDARD_IA (30d) → Delete (365d)` - Move to IA after 30 days, delete after 365
- `No active lifecycle rules` - No enabled lifecycle rules
- `No lifecycle policy` - No lifecycle configuration exists

## Excel Formatting

The generated Excel file includes:
- Auto-adjusted column widths
- Header row formatting
- Sheet named "S3 Bucket Report"
- UTF-8 encoding for special characters

## File Naming Convention

Reports are named with timestamp:
```
S3_Bucket_Report_YYYY-MM-DD_HH-MM-SS.xlsx
```

Example: `S3_Bucket_Report_2025-01-20_00-00-15.xlsx`
