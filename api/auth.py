"""
Authentication API Blueprint
Handles user registration, login, verification, password reset
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
from email_validator import validate_email, EmailNotValidError
import uuid

from models import User, UserRole
from utils.auth import AuthUtils, validate_password_strength, require_auth
from utils.supabase_client import SupabaseAuth


auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register new user
    POST /api/v1/auth/register
    Body: {email, password, name, role, phone}
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['email', 'password', 'name', 'role']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        name = data['name'].strip()
        role = data['role']
        phone = data.get('phone', '').strip()
        
        # Validate email
        try:
            valid = validate_email(email)
            email = valid.email
        except EmailNotValidError as e:
            return jsonify({'error': 'Invalid email address', 'message': str(e)}), 400
        
        # Validate password strength
        is_valid, message = validate_password_strength(password)
        if not is_valid:
            return jsonify({'error': 'Weak password', 'message': message}), 400
        
        # Validate role
        try:
            user_role = UserRole[role.upper()]
        except KeyError:
            return jsonify({'error': 'Invalid role'}), 400
        
        # Check if user already exists
        db_session = current_app.db_session
        existing_user = db_session.query(User).filter_by(email=email).first()
        if existing_user:
            return jsonify({'error': 'User already exists with this email'}), 409
        
        # Hash password
        password_hash = AuthUtils.hash_password(password)
        
        # Create user
        new_user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=password_hash,
            role=user_role,
            name=name,
            phone=phone,
            email_verified=False
        )
        
        db_session.add(new_user)
        db_session.commit()
        
        # Optional: Register with Supabase Auth for additional features
        if current_app.config.get('ENABLE_EMAIL_VERIFICATION'):
            supabase_result = SupabaseAuth.sign_up(
                email, 
                password,
                {'name': name, 'role': role}
            )
            if not supabase_result['success']:
                current_app.logger.warning(f"Supabase registration failed: {supabase_result['error']}")
        
        # Generate tokens
        access_token = AuthUtils.generate_access_token(
            str(new_user.id),
            new_user.role.value,
            new_user.email
        )
        refresh_token = AuthUtils.generate_refresh_token(str(new_user.id))
        
        return jsonify({
            'message': 'User registered successfully',
            'user': {
                'id': str(new_user.id),
                'email': new_user.email,
                'name': new_user.name,
                'role': new_user.role.value,
                'email_verified': new_user.email_verified
            },
            'access_token': access_token,
            'refresh_token': refresh_token
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Registration error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Registration failed', 'message': str(e)}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    User login
    POST /api/v1/auth/login
    Body: {email, password}
    """
    try:
        data = request.get_json()
        
        email = data.get('email', '').lower().strip()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({'error': 'Email and password required'}), 400
        
        # Find user
        db_session = current_app.db_session
        user = db_session.query(User).filter_by(email=email).first()
        
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check if user is disabled
        if user.disabled:
            return jsonify({'error': 'Account disabled'}), 403
        
        # Verify password
        password_valid = AuthUtils.verify_password(user.password_hash, password)
        
        if password_valid == 'rehash_needed':
            # Update password hash with new parameters
            user.password_hash = AuthUtils.hash_password(password)
            db_session.commit()
        elif not password_valid:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Update last login
        user.last_login = datetime.utcnow()
        db_session.commit()
        
        # Generate tokens
        access_token = AuthUtils.generate_access_token(
            str(user.id),
            user.role.value,
            user.email
        )
        refresh_token = AuthUtils.generate_refresh_token(str(user.id))
        
        return jsonify({
            'message': 'Login successful',
            'user': {
                'id': str(user.id),
                'email': user.email,
                'name': user.name,
                'role': user.role.value,
                'email_verified': user.email_verified,
                'avatar_url': user.avatar_url
            },
            'access_token': access_token,
            'refresh_token': refresh_token
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Login error: {str(e)}")
        return jsonify({'error': 'Login failed', 'message': str(e)}), 500


@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    """
    Refresh access token
    POST /api/v1/auth/refresh
    Body: {refresh_token}
    """
    try:
        data = request.get_json()
        refresh_token = data.get('refresh_token')
        
        if not refresh_token:
            return jsonify({'error': 'Refresh token required'}), 400
        
        # Decode refresh token
        payload = AuthUtils.decode_token(refresh_token)
        
        if not payload or payload.get('type') != 'refresh':
            return jsonify({'error': 'Invalid refresh token'}), 401
        
        # Get user
        db_session = current_app.db_session
        user = db_session.query(User).filter_by(id=payload['user_id']).first()
        
        if not user or user.disabled:
            return jsonify({'error': 'Invalid user'}), 401
        
        # Generate new access token
        access_token = AuthUtils.generate_access_token(
            str(user.id),
            user.role.value,
            user.email
        )
        
        return jsonify({
            'access_token': access_token
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Token refresh error: {str(e)}")
        return jsonify({'error': 'Token refresh failed'}), 500


@auth_bp.route('/verify-email', methods=['POST'])
def verify_email():
    """
    Verify email with token
    POST /api/v1/auth/verify-email
    Body: {token}
    """
    try:
        data = request.get_json()
        token = data.get('token')
        
        if not token:
            return jsonify({'error': 'Verification token required'}), 400
        
        # Verify with Supabase
        result = SupabaseAuth.verify_email(token)
        
        if not result['success']:
            return jsonify({'error': 'Email verification failed'}), 400
        
        # Update user in database
        user_data = result['data'].user
        db_session = current_app.db_session
        user = db_session.query(User).filter_by(email=user_data.email).first()
        
        if user:
            user.email_verified = True
            db_session.commit()
        
        return jsonify({'message': 'Email verified successfully'}), 200
        
    except Exception as e:
        current_app.logger.error(f"Email verification error: {str(e)}")
        return jsonify({'error': 'Verification failed'}), 500


@auth_bp.route('/password-reset', methods=['POST'])
def password_reset_request():
    """
    Request password reset
    POST /api/v1/auth/password-reset
    Body: {email}
    """
    try:
        data = request.get_json()
        email = data.get('email', '').lower().strip()
        
        if not email:
            return jsonify({'error': 'Email required'}), 400
        
        # Check if user exists
        db_session = current_app.db_session
        user = db_session.query(User).filter_by(email=email).first()
        
        # Always return success to prevent email enumeration
        if not user:
            return jsonify({'message': 'If the email exists, a reset link will be sent'}), 200
        
        # Send reset email via Supabase
        result = SupabaseAuth.reset_password_request(email)
        
        return jsonify({'message': 'If the email exists, a reset link will be sent'}), 200
        
    except Exception as e:
        current_app.logger.error(f"Password reset error: {str(e)}")
        return jsonify({'error': 'Password reset request failed'}), 500


@auth_bp.route('/logout', methods=['POST'])
@require_auth
def logout():
    """
    Logout user (client should discard tokens)
    POST /api/v1/auth/logout
    """
    # In a stateless JWT system, logout is handled client-side
    # Optionally implement token blacklisting here
    return jsonify({'message': 'Logged out successfully'}), 200


@auth_bp.route('/me', methods=['GET'])
@require_auth
def get_current_user():
    """
    Get current authenticated user
    GET /api/v1/auth/me
    """
    try:
        user_id = request.current_user['user_id']
        
        db_session = current_app.db_session
        user = db_session.query(User).filter_by(id=user_id).first()
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'user': {
                'id': str(user.id),
                'email': user.email,
                'name': user.name,
                'role': user.role.value,
                'phone': user.phone,
                'avatar_url': user.avatar_url,
                'email_verified': user.email_verified,
                'last_login': user.last_login.isoformat() if user.last_login else None
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get current user error: {str(e)}")
        return jsonify({'error': 'Failed to fetch user'}), 500