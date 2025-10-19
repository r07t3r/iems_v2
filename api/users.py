"""
User Management API Blueprint
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime

from models import User
from utils.auth import require_auth, require_roles, AuthUtils
from utils.supabase_client import SupabaseStorage


users_bp = Blueprint('users', __name__)


@users_bp.route('/me', methods=['PATCH'])
@require_auth
def update_profile():
    """
    Update current user profile
    PATCH /api/v1/users/me
    Body: {name, phone}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        data = request.get_json()
        
        user = db_session.query(User).filter_by(id=user_id).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if 'name' in data:
            user.name = data['name']
        
        if 'phone' in data:
            user.phone = data['phone']
        
        user.updated_at = datetime.utcnow()
        db_session.commit()
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': {
                'id': str(user.id),
                'name': user.name,
                'phone': user.phone
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Update profile error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to update profile'}), 500


@users_bp.route('/me/avatar', methods=['POST'])
@require_auth
def upload_avatar():
    """Upload user avatar"""
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file type
        allowed_extensions = {'jpg', 'jpeg', 'png'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_ext not in allowed_extensions:
            return jsonify({'error': 'Only JPG, JPEG, PNG allowed'}), 400
        
        # Upload to Supabase
        file_data = file.read()
        result = SupabaseStorage.upload_avatar(user_id, file_data, file_ext)
        
        if not result['success']:
            return jsonify({'error': 'Upload failed'}), 500
        
        # Update user record
        user = db_session.query(User).filter_by(id=user_id).first()
        user.avatar_url = result['url']
        db_session.commit()
        
        return jsonify({
            'message': 'Avatar uploaded successfully',
            'avatar_url': result['url']
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Upload avatar error: {str(e)}")
        return jsonify({'error': 'Failed to upload avatar'}), 500