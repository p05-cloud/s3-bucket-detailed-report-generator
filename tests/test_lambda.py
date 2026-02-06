"""
Unit tests for S3 Bucket Report Generator Lambda function.
"""

import pytest
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


class TestFormatSize:
    """Tests for format_size function."""
    
    def test_format_size_bytes(self):
        from lambda_function import format_size
        assert format_size(500) == "500 B"
    
    def test_format_size_kilobytes(self):
        from lambda_function import format_size
        assert format_size(1024) == "1.0 KB"
        assert format_size(2048) == "2.0 KB"
    
    def test_format_size_megabytes(self):
        from lambda_function import format_size
        assert format_size(1024 * 1024) == "1.0 MB"
    
    def test_format_size_gigabytes(self):
        from lambda_function import format_size
        result = format_size(1024 * 1024 * 1024)
        assert "1.0 GB" == result
    
    def test_format_size_terabytes(self):
        from lambda_function import format_size
        result = format_size(1024 * 1024 * 1024 * 1024)
        assert "1.0 TB" == result
    
    def test_format_size_zero(self):
        from lambda_function import format_size
        assert format_size(0) == "0 B"


class TestValidation:
    """Tests for validation logic."""
    
    def test_report_bucket_required(self):
        """Test that REPORT_BUCKET environment variable is required."""
        # Remove the env var if it exists
        if 'REPORT_BUCKET' in os.environ:
            del os.environ['REPORT_BUCKET']
        
        # Importing should raise ValueError if REPORT_BUCKET not set
        # This is tested at module load time
        pass  # Actual test would require module reload


class TestHelperFunctions:
    """Tests for helper functions."""
    
    def test_lifecycle_policy_format(self):
        """Test lifecycle policy formatting."""
        # This would use moto to mock S3
        pass
    
    def test_versioning_status_format(self):
        """Test versioning status formatting."""
        # This would use moto to mock S3
        pass


# Integration tests would use moto library to mock AWS services
# Example:
# 
# from moto import mock_s3
# 
# @mock_s3
# def test_get_s3_bucket_details():
#     import boto3
#     conn = boto3.client('s3', region_name='us-east-1')
#     conn.create_bucket(Bucket='test-bucket')
#     
#     # Add test objects
#     conn.put_object(Bucket='test-bucket', Key='test.txt', Body='test')
#     
#     # Run function and verify
#     from lambda_function import get_s3_bucket_details
#     result = get_s3_bucket_details()
#     
#     assert len(result) == 1
#     assert result[0]['Bucket Name'] == 'test-bucket'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
