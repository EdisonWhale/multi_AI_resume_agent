"""File storage service using S3/MinIO."""

from typing import Optional, Dict, Any
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from ..core.config import settings
from ..core.logging import get_logger

logger = get_logger(__name__)

# Global S3 client
_s3_client: Optional[Any] = None


async def get_s3_client():
    """Get or create S3/MinIO client."""
    global _s3_client
    
    if _s3_client is None:
        try:
            # Configure S3 client
            session = boto3.Session(
                aws_access_key_id=settings.s3.access_key_id,
                aws_secret_access_key=settings.s3.secret_access_key,
                region_name=settings.s3.region
            )
            
            # Use custom endpoint for MinIO
            if settings.s3.endpoint_url:
                _s3_client = session.client(
                    's3',
                    endpoint_url=settings.s3.endpoint_url,
                    use_ssl=False if "localhost" in settings.s3.endpoint_url else True
                )
            else:
                _s3_client = session.client('s3')
            
            # Test connection
            await _test_s3_connection()
            logger.info("S3/MinIO connection established")
            
        except Exception as e:
            logger.error("Failed to connect to S3/MinIO", error=str(e))
            raise
    
    return _s3_client


async def _test_s3_connection() -> None:
    """Test S3 connection and bucket access."""
    try:
        client = await get_s3_client()
        
        # Try to head bucket
        client.head_bucket(Bucket=settings.s3.bucket_name)
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == '404':
            # Bucket doesn't exist, try to create it
            await _create_bucket()
        else:
            raise
    except NoCredentialsError:
        logger.error("S3 credentials not provided")
        raise


async def _create_bucket() -> None:
    """Create S3 bucket if it doesn't exist."""
    try:
        client = await get_s3_client()
        
        if settings.s3.region == 'us-east-1':
            # us-east-1 doesn't need LocationConstraint
            client.create_bucket(Bucket=settings.s3.bucket_name)
        else:
            client.create_bucket(
                Bucket=settings.s3.bucket_name,
                CreateBucketConfiguration={'LocationConstraint': settings.s3.region}
            )
        
        logger.info("S3 bucket created", bucket=settings.s3.bucket_name)
        
    except ClientError as e:
        if e.response['Error']['Code'] != 'BucketAlreadyOwnedByYou':
            raise


async def upload_file(
    file_content: bytes,
    key: str,
    content_type: str = "application/octet-stream",
    metadata: Optional[Dict[str, str]] = None
) -> bool:
    """Upload file to S3/MinIO."""
    try:
        client = await get_s3_client()
        
        extra_args = {
            'ContentType': content_type,
        }
        
        if metadata:
            extra_args['Metadata'] = metadata
        
        client.put_object(
            Bucket=settings.s3.bucket_name,
            Key=key,
            Body=file_content,
            **extra_args
        )
        
        logger.info("File uploaded", key=key, size=len(file_content))
        return True
        
    except Exception as e:
        logger.error("File upload failed", key=key, error=str(e))
        return False


async def download_file(key: str) -> Optional[bytes]:
    """Download file from S3/MinIO."""
    try:
        client = await get_s3_client()
        
        response = client.get_object(
            Bucket=settings.s3.bucket_name,
            Key=key
        )
        
        content = response['Body'].read()
        logger.info("File downloaded", key=key, size=len(content))
        return content
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'NoSuchKey':
            logger.warning("File not found", key=key)
        else:
            logger.error("File download failed", key=key, error=str(e))
        return None
    except Exception as e:
        logger.error("File download failed", key=key, error=str(e))
        return None


async def delete_file(key: str) -> bool:
    """Delete file from S3/MinIO."""
    try:
        client = await get_s3_client()
        
        client.delete_object(
            Bucket=settings.s3.bucket_name,
            Key=key
        )
        
        logger.info("File deleted", key=key)
        return True
        
    except Exception as e:
        logger.error("File deletion failed", key=key, error=str(e))
        return False


async def generate_presigned_url(
    key: str,
    expiration: int = 3600,
    method: str = 'get_object'
) -> Optional[str]:
    """Generate presigned URL for file access."""
    try:
        client = await get_s3_client()
        
        url = client.generate_presigned_url(
            method,
            Params={'Bucket': settings.s3.bucket_name, 'Key': key},
            ExpiresIn=expiration
        )
        
        return url
        
    except Exception as e:
        logger.error("Presigned URL generation failed", key=key, error=str(e))
        return None


async def list_files(prefix: str = "", limit: int = 1000) -> list:
    """List files in S3/MinIO bucket."""
    try:
        client = await get_s3_client()
        
        kwargs = {
            'Bucket': settings.s3.bucket_name,
            'MaxKeys': limit
        }
        
        if prefix:
            kwargs['Prefix'] = prefix
        
        response = client.list_objects_v2(**kwargs)
        
        files = []
        if 'Contents' in response:
            for obj in response['Contents']:
                files.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'],
                    'etag': obj['ETag'].strip('"')
                })
        
        return files
        
    except Exception as e:
        logger.error("File listing failed", prefix=prefix, error=str(e))
        return []


async def get_file_info(key: str) -> Optional[Dict[str, Any]]:
    """Get file metadata."""
    try:
        client = await get_s3_client()
        
        response = client.head_object(
            Bucket=settings.s3.bucket_name,
            Key=key
        )
        
        return {
            'key': key,
            'size': response['ContentLength'],
            'last_modified': response['LastModified'],
            'content_type': response.get('ContentType', ''),
            'etag': response['ETag'].strip('"'),
            'metadata': response.get('Metadata', {})
        }
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'NoSuchKey':
            logger.warning("File not found", key=key)
        else:
            logger.error("File info failed", key=key, error=str(e))
        return None
    except Exception as e:
        logger.error("File info failed", key=key, error=str(e))
        return None


async def cleanup_storage() -> None:
    """Cleanup storage connections."""
    global _s3_client
    
    if _s3_client:
        # S3 client doesn't need explicit cleanup
        _s3_client = None
        logger.info("S3 client cleaned up")