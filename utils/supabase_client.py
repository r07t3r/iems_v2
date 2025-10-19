"""
Supabase Client Integration
Handles Supabase Auth and Storage operations
"""
from supabase import create_client, Client
from flask import current_app
from typing import Optional, Dict, Any
import uuid
from datetime import datetime


class SupabaseClient:
    """Singleton Supabase client wrapper"""
    
    _instance: Optional[Client] = None
    
    @classmethod
    def get_client(cls) -> Client:
        """Get or create Supabase client instance"""
        if cls._instance is None:
            cls._instance = create_client(
                current_app.config['SUPABASE_URL'],
                current_app.config['SUPABASE_ANON_KEY']
            )
        return cls._instance
    
    @classmethod
    def get_admin_client(cls) -> Client:
        """Get Supabase client with service role key (admin privileges)"""
        return create_client(
            current_app.config['SUPABASE_URL'],
            current_app.config['SUPABASE_SERVICE_KEY']
        )


class SupabaseAuth:
    """Supabase authentication operations"""
    
    @staticmethod
    def sign_up(email: str, password: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Register new user with Supabase Auth"""
        try:
            client = SupabaseClient.get_client()
            response = client.auth.sign_up({
                'email': email,
                'password': password,
                'options': {
                    'data': metadata or {}
                }
            })
            return {'success': True, 'data': response}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def sign_in(email: str, password: str) -> Dict[str, Any]:
        """Sign in user with Supabase Auth"""
        try:
            client = SupabaseClient.get_client()
            response = client.auth.sign_in_with_password({
                'email': email,
                'password': password
            })
            return {'success': True, 'data': response}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def verify_email(token: str) -> Dict[str, Any]:
        """Verify email with token"""
        try:
            client = SupabaseClient.get_client()
            response = client.auth.verify_otp({
                'token': token,
                'type': 'email'
            })
            return {'success': True, 'data': response}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def reset_password_request(email: str) -> Dict[str, Any]:
        """Send password reset email"""
        try:
            client = SupabaseClient.get_client()
            response = client.auth.reset_password_email(email)
            return {'success': True, 'data': response}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def update_user(user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update user metadata"""
        try:
            client = SupabaseClient.get_admin_client()
            response = client.auth.admin.update_user_by_id(
                user_id,
                updates
            )
            return {'success': True, 'data': response}
        except Exception as e:
            return {'success': False, 'error': str(e)}


class SupabaseStorage:
    """Supabase storage operations for file uploads"""
    
    BUCKET_NAME = 'iems-files'
    
    @staticmethod
    def upload_file(file_path: str, file_data: bytes, content_type: str = None) -> Dict[str, Any]:
        """Upload file to Supabase Storage"""
        try:
            client = SupabaseClient.get_client()
            
            # Ensure bucket exists
            buckets = client.storage.list_buckets()
            if not any(b.name == SupabaseStorage.BUCKET_NAME for b in buckets):
                client.storage.create_bucket(SupabaseStorage.BUCKET_NAME)
            
            # Upload file
            response = client.storage.from_(SupabaseStorage.BUCKET_NAME).upload(
                file_path,
                file_data,
                {'content-type': content_type} if content_type else {}
            )
            
            # Get public URL
            public_url = client.storage.from_(SupabaseStorage.BUCKET_NAME).get_public_url(file_path)
            
            return {
                'success': True,
                'path': file_path,
                'url': public_url
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def delete_file(file_path: str) -> Dict[str, Any]:
        """Delete file from Supabase Storage"""
        try:
            client = SupabaseClient.get_client()
            response = client.storage.from_(SupabaseStorage.BUCKET_NAME).remove([file_path])
            return {'success': True, 'data': response}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def get_signed_url(file_path: str, expires_in: int = 3600) -> Dict[str, Any]:
        """Get signed URL for private file access"""
        try:
            client = SupabaseClient.get_client()
            response = client.storage.from_(SupabaseStorage.BUCKET_NAME).create_signed_url(
                file_path,
                expires_in
            )
            return {'success': True, 'url': response['signedURL']}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def upload_avatar(user_id: str, file_data: bytes, file_extension: str) -> Dict[str, Any]:
        """Upload user avatar"""
        file_path = f"avatars/{user_id}.{file_extension}"
        return SupabaseStorage.upload_file(file_path, file_data, f"image/{file_extension}")
    
    @staticmethod
    def upload_student_document(student_id: str, document_type: str, file_data: bytes, 
                                filename: str) -> Dict[str, Any]:
        """Upload student document"""
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        file_path = f"students/{student_id}/{document_type}/{timestamp}_{filename}"
        return SupabaseStorage.upload_file(file_path, file_data)


class SupabaseRealtime:
    """Supabase realtime subscriptions for notifications"""
    
    @staticmethod
    def subscribe_to_messages(user_id: str, callback):
        """Subscribe to new messages for user"""
        client = SupabaseClient.get_client()
        
        def handle_payload(payload):
            if payload['eventType'] == 'INSERT':
                callback(payload['new'])
        
        # Subscribe to messages table
        client.table('messages').on('INSERT', handle_payload).filter(
            'recipient_id', 'eq', user_id
        ).subscribe()
    
    @staticmethod
    def subscribe_to_attendance(student_id: str, callback):
        """Subscribe to attendance updates for student"""
        client = SupabaseClient.get_client()
        
        def handle_payload(payload):
            if payload['eventType'] == 'INSERT':
                callback(payload['new'])
        
        client.table('attendance').on('INSERT', handle_payload).filter(
            'student_id', 'eq', student_id
        ).subscribe()