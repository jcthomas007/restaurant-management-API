import boto3
from botocore.exceptions import ClientError
from fastapi import UploadFile
from typing import Optional
import uuid
import magic
import os

from app.core.config import settings
from app.core.exceptions import ValidationException, FileTooLargeException


class FileService:
    
    @staticmethod
    def get_s3_client():
        """Get S3 client"""
        return boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )
    
    @staticmethod
    def validate_image_file(file: UploadFile) -> None:
        """Validate uploaded image file"""
        # Check file size
        file.file.seek(0, 2)  # Seek to end
        file_size = file.file.tell()
        file.file.seek(0)  # Reset to beginning
        
        max_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024  # Convert to bytes
        if file_size > max_size:
            raise FileTooLargeException(f"File size must be less than {settings.MAX_FILE_SIZE_MB}MB")
        
        # Check content type
        if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
            raise ValidationException(
                f"Invalid file type. Allowed types: {', '.join(settings.ALLOWED_IMAGE_TYPES)}"
            )
        
        # Validate file content using python-magic (if available)
        try:
            file_content = file.file.read(1024)  # Read first 1KB
            file.file.seek(0)  # Reset
            
            file_type = magic.from_buffer(file_content, mime=True)
            if file_type not in settings.ALLOWED_IMAGE_TYPES:
                raise ValidationException("File content doesn't match declared type")
        except ImportError:
            # python-magic not available, skip content validation
            pass
    
    @staticmethod
    async def upload_image(file: UploadFile, path_prefix: str) -> str:
        """Upload image to S3 and return URL"""
        try:
            # Generate unique filename
            file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
            unique_filename = f"{uuid.uuid4()}.{file_extension}"
            s3_key = f"{path_prefix}/{unique_filename}"
            
            # Upload to S3
            s3_client = FileService.get_s3_client()
            
            file_content = await file.read()
            
            s3_client.put_object(
                Bucket=settings.AWS_S3_BUCKET,
                Key=s3_key,
                Body=file_content,
                ContentType=file.content_type,
                CacheControl='max-age=86400'  # 24 hours
            )
            
            # Construct URL
            file_url = f"https://{settings.AWS_S3_BUCKET}.s3.{settings.AWS_REGION}.amazonaws.com/{s3_key}"
            return file_url
            
        except ClientError as e:
            raise ValidationException(f"Failed to upload file: {str(e)}")
        except Exception as e:
            raise ValidationException(f"Upload failed: {str(e)}")
    
    @staticmethod
    async def delete_file(file_url: str) -> bool:
        """Delete file from S3"""
        try:
            # Extract S3 key from URL
            if not file_url.startswith(f"https://{settings.AWS_S3_BUCKET}.s3"):
                return False
            
            s3_key = file_url.split(f"{settings.AWS_S3_BUCKET}.s3.{settings.AWS_REGION}.amazonaws.com/")[1]
            
            s3_client = FileService.get_s3_client()
            s3_client.delete_object(
                Bucket=settings.AWS_S3_BUCKET,
                Key=s3_key
            )
            return True
            
        except Exception:
            return False