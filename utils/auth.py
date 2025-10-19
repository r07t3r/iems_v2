"""
Authentication & Authorization Utilities
JWT handling, password hashing, role-based access control
"""
import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from typing import Optional, Dict, Any, List
import uuid


# Initialize Argon2 password hasher (OWASP recommended)
ph = PasswordHasher()


class AuthUtils:
    """Authentication utility functions"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using Argon2id"""
        return ph.hash(password)
    
    @staticmethod
    def verify_password(password_hash: str, password: str) -> bool:
        """Verify password against hash"""
        try:
            ph.verify(password_hash, password)
            # Check if rehash is needed (Argon2 parameters changed)
            if ph.check_needs_rehash(password_hash):
                return 'rehash_needed'
            return True
        except VerifyMismatchError:
            return False
    
    @staticmethod
    def generate_access_token(user_id: str, role: str, email: str) -> str:
        """Generate JWT access token"""
        payload = {
            'user_id': str(user_id),
            'role': role,
            'email': email,
            'type': 'access',
            'exp': datetime.utcnow() + current_app.config['JWT_ACCESS_TOKEN_EXPIRES'],
            'iat': datetime.utcnow(),
            'jti': str(uuid.uuid4())
        }
        return jwt.encode(
            payload,
            current_app.config['JWT_SECRET_KEY'],
            algorithm=current_app.config['JWT_ALGORITHM']
        )
    
    @staticmethod
    def generate_refresh_token(user_id: str) -> str:
        """Generate JWT refresh token"""
        payload = {
            'user_id': str(user_id),
            'type': 'refresh',
            'exp': datetime.utcnow() + current_app.config['JWT_REFRESH_TOKEN_EXPIRES'],
            'iat': datetime.utcnow(),
            'jti': str(uuid.uuid4())
        }
        return jwt.encode(
            payload,
            current_app.config['JWT_SECRET_KEY'],
            algorithm=current_app.config['JWT_ALGORITHM']
        )
    
    @staticmethod
    def decode_token(token: str) -> Optional[Dict[str, Any]]:
        """Decode and validate JWT token"""
        try:
            payload = jwt.decode(
                token,
                current_app.config['JWT_SECRET_KEY'],
                algorithms=[current_app.config['JWT_ALGORITHM']]
            )
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    @staticmethod
    def extract_token_from_header() -> Optional[str]:
        """Extract JWT token from Authorization header"""
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            return auth_header.split(' ')[1]
        return None


def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = AuthUtils.extract_token_from_header()
        
        if not token:
            return jsonify({'error': 'Missing authentication token'}), 401
        
        payload = AuthUtils.decode_token(token)
        
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        if payload.get('type') != 'access':
            return jsonify({'error': 'Invalid token type'}), 401
        
        # Attach user info to request context
        request.current_user = payload
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_roles(*allowed_roles: str):
    """Decorator to require specific roles"""
    def decorator(f):
        @wraps(f)
        @require_auth
        def decorated_function(*args, **kwargs):
            user_role = request.current_user.get('role')
            
            if user_role not in allowed_roles:
                return jsonify({
                    'error': 'Insufficient permissions',
                    'message': f'Required roles: {", ".join(allowed_roles)}'
                }), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator


def get_current_user() -> Optional[Dict[str, Any]]:
    """Get current authenticated user from request context"""
    return getattr(request, 'current_user', None)


class PermissionChecker:
    """RBAC Permission checking"""
    
    # Define role hierarchy (higher roles inherit lower role permissions)
    ROLE_HIERARCHY = {
        'superadmin': 5,
        'proprietor': 4,
        'teacher': 3,
        'guardian': 2,
        'student': 1
    }
    
    @classmethod
    def has_role(cls, user_role: str, required_role: str) -> bool:
        """Check if user role meets required role level"""
        user_level = cls.ROLE_HIERARCHY.get(user_role, 0)
        required_level = cls.ROLE_HIERARCHY.get(required_role, 0)
        return user_level >= required_level
    
    @classmethod
    def can_access_school(cls, user_id: str, school_id: str, db_session) -> bool:
        """Check if user can access school resources"""
        from models import User, School, Teacher
        
        user = db_session.query(User).filter_by(id=user_id).first()
        if not user:
            return False
        
        # Superadmin can access all schools
        if user.role.value == 'superadmin':
            return True
        
        # Proprietor can access their schools
        if user.role.value == 'proprietor':
            school = db_session.query(School).filter_by(
                id=school_id,
                proprietor_user_id=user_id
            ).first()
            return school is not None
        
        # Teacher can access their school
        if user.role.value == 'teacher':
            teacher = db_session.query(Teacher).filter_by(
                user_id=user_id,
                school_id=school_id
            ).first()
            return teacher is not None
        
        return False
    
    @classmethod
    def can_access_student(cls, user_id: str, student_id: str, db_session) -> bool:
        """Check if user can access student data"""
        from models import User, Student
        
        user = db_session.query(User).filter_by(id=user_id).first()
        student = db_session.query(Student).filter_by(id=student_id).first()
        
        if not user or not student:
            return False
        
        # Superadmin can access all students
        if user.role.value == 'superadmin':
            return True
        
        # Check school access
        if cls.can_access_school(user_id, str(student.school_id), db_session):
            return True
        
        # Guardian can access their children (check guardian_info)
        if user.role.value == 'guardian':
            guardian_info = student.guardian_info or {}
            guardian_ids = guardian_info.get('guardian_ids', [])
            return str(user_id) in guardian_ids
        
        # Student can access their own data
        if user.role.value == 'student' and str(student.user_id) == str(user_id):
            return True
        
        return False


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validate password strength following OWASP guidelines
    Allow long passphrases, no unnecessary composition rules
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if len(password) > 128:
        return False, "Password must be less than 128 characters"
    
    # Check for common weak passwords (basic check)
    common_passwords = ['password', '12345678', 'qwerty', 'admin', 'letmein']
    if password.lower() in common_passwords:
        return False, "Password is too common"
    
    return True, "Password is valid"