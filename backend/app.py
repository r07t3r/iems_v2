"""
Flask Application Factory
Creates and configures the Flask application with all extensions
"""
import os
from flask import Flask, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration

from config import get_config
from models import Base


# Initialize extensions
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100 per hour"]
)

# Database session
db_session = None


def create_app(config_name=None):
    """Application factory pattern"""
    app = Flask(__name__, static_folder='../frontend/dist', static_url_path='')
    
    # Load configuration
    config_obj = get_config(config_name)
    app.config.from_object(config_obj)
    
    # Initialize Sentry if DSN is provided
    if app.config.get('SENTRY_DSN'):
        sentry_sdk.init(
            dsn=app.config['SENTRY_DSN'],
            integrations=[FlaskIntegration()],
            environment=app.config['SENTRY_ENVIRONMENT'],
            traces_sample_rate=0.1,
        )
    
    # Initialize extensions
    init_extensions(app)
    init_database(app)
    init_blueprints(app)
    init_error_handlers(app)
    init_security_headers(app)
    
    # Serve frontend
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        """Serve the frontend SPA"""
        if path and os.path.exists(os.path.join(app.static_folder, path)):
            return app.send_static_file(path)
        return app.send_static_file('index.html')
    
    # Health check endpoint
    @app.route('/health')
    def health():
        return jsonify({'status': 'healthy', 'service': 'I.E.M.S API'}), 200
    
    return app


def init_extensions(app):
    """Initialize Flask extensions"""
    # CORS
    CORS(app, origins=app.config['CORS_ORIGINS'], supports_credentials=True)
    
    # Rate limiting
    limiter.init_app(app)


def init_database(app):
    """Initialize database connection and session"""
    global db_session
    
    engine = create_engine(
        app.config['SQLALCHEMY_DATABASE_URI'],
        **app.config['SQLALCHEMY_ENGINE_OPTIONS']
    )
    
    # Create tables (in production, use Alembic migrations)
    if app.config['DEBUG']:
        Base.metadata.create_all(engine)
    
    session_factory = sessionmaker(bind=engine)
    db_session = scoped_session(session_factory)
    
    # Attach to app for easy access
    app.db_session = db_session
    
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db_session.remove()


def init_blueprints(app):
    """Register all blueprints"""
    from api.auth import auth_bp
    from api.users import users_bp
    from api.schools import schools_bp
    from api.students import students_bp
    from api.classes import classes_bp
    from api.attendance import attendance_bp
    from api.grades import grades_bp
    from api.messages import messages_bp
    from api.events import events_bp
    
    # Register with /api/v1 prefix
    api_prefix = '/api/v1'
    app.register_blueprint(auth_bp, url_prefix=f'{api_prefix}/auth')
    app.register_blueprint(users_bp, url_prefix=f'{api_prefix}/users')
    app.register_blueprint(schools_bp, url_prefix=f'{api_prefix}/schools')
    app.register_blueprint(students_bp, url_prefix=f'{api_prefix}/students')
    app.register_blueprint(classes_bp, url_prefix=f'{api_prefix}/classes')
    app.register_blueprint(attendance_bp, url_prefix=f'{api_prefix}/attendance')
    app.register_blueprint(grades_bp, url_prefix=f'{api_prefix}/grades')
    app.register_blueprint(messages_bp, url_prefix=f'{api_prefix}/messages')
    app.register_blueprint(events_bp, url_prefix=f'{api_prefix}/events')


def init_error_handlers(app):
    """Initialize global error handlers"""
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad request', 'message': str(error)}), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({'error': 'Unauthorized', 'message': 'Authentication required'}), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'error': 'Forbidden', 'message': 'Insufficient permissions'}), 403
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found', 'message': 'Resource not found'}), 404
    
    @app.errorhandler(429)
    def ratelimit_exceeded(error):
        return jsonify({'error': 'Too many requests', 'message': str(error)}), 429
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f'Internal server error: {error}')
        return jsonify({'error': 'Internal server error', 'message': 'An unexpected error occurred'}), 500


def init_security_headers(app):
    """Add security headers to all responses"""
    
    @app.after_request
    def set_security_headers(response):
        for header, value in app.config['SECURITY_HEADERS'].items():
            response.headers[header] = value
        return response


if __name__ == '__main__':
    app = create_app()
    app.run(
        host=app.config['HOST'],
        port=app.config['PORT'],
        debug=app.config['DEBUG']
    )