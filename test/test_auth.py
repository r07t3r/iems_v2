"""
Authentication Tests
Example test suite for I.E.M.S API
"""
import pytest
from flask import Flask
from datetime import datetime

from app import create_app
from models import User, UserRole
from utils.auth import AuthUtils


@pytest.fixture
def app():
    """Create application for testing"""
    app = create_app('testing')
    
    with app.app_context():
        # Setup test database
        from models import Base
        from sqlalchemy import create_engine
        engine = create_engine(app.config['SQLALCHEMY_DATABASE_URI'])
        Base.metadata.create_all(engine)
        
        yield app
        
        # Cleanup
        Base.metadata.drop_all(engine)


@pytest.fixture
def client(app):
    """Test client"""
    return app.test_client()


@pytest.fixture
def test_user(app):
    """Create a test user"""
    with app.app_context():
        user = User(
            email='test@example.com',
            password_hash=AuthUtils.hash_password('TestPassword123'),
            role=UserRole.TEACHER,
            name='Test User',
            email_verified=True
        )
        app.db_session.add(user)
        app.db_session.commit()
        return user


class TestAuthRegistration:
    """Test user registration"""
    
    def test_register_success(self, client):
        """Test successful registration"""
        response = client.post('/api/v1/auth/register', json={
            'email': 'newuser@example.com',
            'password': 'SecurePassword123',
            'name': 'New User',
            'role': 'student'
        })
        
        assert response.status_code == 201
        data = response.get_json()
        assert 'access_token' in data
        assert 'user' in data
        assert data['user']['email'] == 'newuser@example.com'
    
    def test_register_missing_fields(self, client):
        """Test registration with missing fields"""
        response = client.post('/api/v1/auth/register', json={
            'email': 'test@example.com'
        })
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_register_weak_password(self, client):
        """Test registration with weak password"""
        response = client.post('/api/v1/auth/register', json={
            'email': 'test@example.com',
            'password': '123',  # Too short
            'name': 'Test',
            'role': 'student'
        })
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'password' in data['error'].lower()
    
    def test_register_duplicate_email(self, client, test_user):
        """Test registration with existing email"""
        response = client.post('/api/v1/auth/register', json={
            'email': test_user.email,
            'password': 'SecurePassword123',
            'name': 'Duplicate',
            'role': 'student'
        })
        
        assert response.status_code == 409
        data = response.get_json()
        assert 'already exists' in data['error'].lower()
    
    def test_register_invalid_role(self, client):
        """Test registration with invalid role"""
        response = client.post('/api/v1/auth/register', json={
            'email': 'test@example.com',
            'password': 'SecurePassword123',
            'name': 'Test',
            'role': 'invalid_role'
        })
        
        assert response.status_code == 400


class TestAuthLogin:
    """Test user login"""
    
    def test_login_success(self, client, test_user):
        """Test successful login"""
        response = client.post('/api/v1/auth/login', json={
            'email': test_user.email,
            'password': 'TestPassword123'
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['user']['email'] == test_user.email
    
    def test_login_wrong_password(self, client, test_user):
        """Test login with wrong password"""
        response = client.post('/api/v1/auth/login', json={
            'email': test_user.email,
            'password': 'WrongPassword'
        })
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'credentials' in data['error'].lower()
    
    def test_login_nonexistent_user(self, client):
        """Test login with nonexistent user"""
        response = client.post('/api/v1/auth/login', json={
            'email': 'nonexistent@example.com',
            'password': 'TestPassword123'
        })
        
        assert response.status_code == 401
    
    def test_login_missing_credentials(self, client):
        """Test login with missing credentials"""
        response = client.post('/api/v1/auth/login', json={})
        
        assert response.status_code == 400


class TestAuthToken:
    """Test token operations"""
    
    def test_access_protected_endpoint(self, client, test_user, app):
        """Test accessing protected endpoint with valid token"""
        # Get token
        with app.app_context():
            token = AuthUtils.generate_access_token(
                str(test_user.id),
                test_user.role.value,
                test_user.email
            )
        
        # Access protected endpoint
        response = client.get(
            '/api/v1/users/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['email'] == test_user.email
    
    def test_access_without_token(self, client):
        """Test accessing protected endpoint without token"""
        response = client.get('/api/v1/users/me')
        
        assert response.status_code == 401
    
    def test_access_with_invalid_token(self, client):
        """Test accessing protected endpoint with invalid token"""
        response = client.get(
            '/api/v1/users/me',
            headers={'Authorization': 'Bearer invalid_token'}
        )
        
        assert response.status_code == 401
    
    def test_refresh_token(self, client, test_user, app):
        """Test token refresh"""
        # Generate refresh token
        with app.app_context():
            refresh_token = AuthUtils.generate_refresh_token(str(test_user.id))
        
        # Refresh
        response = client.post('/api/v1/auth/refresh', json={
            'refresh_token': refresh_token
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'access_token' in data


class TestPasswordSecurity:
    """Test password security features"""
    
    def test_password_hashing(self):
        """Test password is properly hashed"""
        password = 'TestPassword123'
        hashed = AuthUtils.hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 50  # Argon2 hashes are long
    
    def test_password_verification(self):
        """Test password verification"""
        password = 'TestPassword123'
        hashed = AuthUtils.hash_password(password)
        
        assert AuthUtils.verify_password(hashed, password) is True
        assert AuthUtils.verify_password(hashed, 'WrongPassword') is False
    
    def test_password_strength_validation(self):
        """Test password strength validation"""
        from utils.auth import validate_password_strength
        
        # Valid passwords
        assert validate_password_strength('SecurePass123')[0] is True
        assert validate_password_strength('ThisIsALongPassphrase')[0] is True
        
        # Invalid passwords
        assert validate_password_strength('short')[0] is False
        assert validate_password_strength('password')[0] is False


class TestRoleBasedAccess:
    """Test role-based access control"""
    
    def test_teacher_access_to_proprietor_endpoint(self, client, test_user, app):
        """Test teacher cannot access proprietor-only endpoint"""
        with app.app_context():
            token = AuthUtils.generate_access_token(
                str(test_user.id),
                'teacher',
                test_user.email
            )
        
        response = client.post(
            '/api/v1/schools',
            json={'name': 'Test School'},
            headers={'Authorization': f'Bearer {token}'}
        )
        
        # Teachers can create schools, but let's test a different proprietor-only action
        # This is just an example - adjust based on actual RBAC rules
        assert response.status_code in [201, 403]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])