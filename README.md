# I.E.M.S Backend - Integrated Educational Management System

Production-grade Flask REST API backend for I.E.M.S with Supabase integration.

## 🏗️ Architecture

- **Framework**: Flask 3.0 with Blueprint architecture
- **Database**: PostgreSQL (Supabase hosted)
- **ORM**: SQLAlchemy 2.0 + Alembic migrations
- **Authentication**: JWT (Argon2 password hashing)
- **Storage**: Supabase Storage for files
- **Security**: OWASP compliant, CORS, rate limiting

## 📁 Project Structure

```
backend/
├── app.py                  # Application factory
├── config.py               # Environment configurations
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
│
├── models/                # SQLAlchemy models
│   └── __init__.py        # User, School, Student, etc.
│
├── api/                   # API blueprints
│   ├── auth.py            # Authentication endpoints
│   ├── users.py           # User management
│   ├── schools.py         # School management
│   ├── students.py        # Student enrollment
│   ├── classes.py         # Class & timetable
│   ├── attendance.py      # Attendance tracking
│   ├── grades.py          # Grade management
│   ├── messages.py        # Messaging system
│   └── events.py          # Events/calendar
│
├── utils/                 # Utilities
│   ├── auth.py            # Auth helpers, RBAC
│   └── supabase_client.py # Supabase integration
│
├── alembic/               # Database migrations
│   ├── env.py
│   └── versions/
│
└── tests/                 # Test suite
    ├── test_auth.py
    ├── test_students.py
    └── test_attendance.py
```

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.10+
- PostgreSQL (or Supabase account)
- Node.js 18+ (for frontend)

### 2. Environment Setup

```bash
# Clone repository
git clone <your-repo-url>
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
```

### 3. Configure Environment Variables

Edit `.env` with your Supabase credentials:

```bash
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-key
DATABASE_URL=postgresql://postgres:[password]@db.[project].supabase.co:5432/postgres

# Generate secure secret keys
SECRET_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')
JWT_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')
```

### 4. Database Setup

```bash
# Initialize Alembic
alembic init alembic

# Create initial migration
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

### 5. Run Development Server

```bash
# Start Flask server
python app.py

# Server runs on http://localhost:5000
```

## 🔐 Authentication Flow

### Register User

```bash
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "teacher@school.com",
  "password": "SecurePassword123",
  "name": "John Doe",
  "role": "teacher",
  "phone": "+1234567890"
}
```

### Login

```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "teacher@school.com",
  "password": "SecurePassword123"
}

# Response includes access_token and refresh_token
```

### Use Token

```bash
GET /api/v1/users/me
Authorization: Bearer <access_token>
```

## 📚 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register user
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/refresh` - Refresh token
- `POST /api/v1/auth/verify-email` - Verify email
- `POST /api/v1/auth/password-reset` - Reset password
- `GET /api/v1/auth/me` - Get current user

### Students
- `POST /api/v1/students` - Enroll student
- `GET /api/v1/students/<id>` - Get student
- `PATCH /api/v1/students/<id>` - Update student
- `POST /api/v1/students/<id>/upload-document` - Upload document
- `GET /api/v1/students/school/<school_id>` - List students

### Classes
- `POST /api/v1/classes` - Create class
- `GET /api/v1/classes/<id>` - Get class
- `POST /api/v1/classes/<id>/enroll` - Enroll student
- `GET /api/v1/classes/<id>/students` - List students
- `POST /api/v1/classes/<id>/timetable` - Add timetable entry
- `GET /api/v1/classes/<id>/timetable` - Get timetable

### Attendance
- `POST /api/v1/attendance/mark` - Bulk mark attendance
- `GET /api/v1/attendance/student/<id>` - Student attendance
- `GET /api/v1/attendance/class/<id>` - Class attendance
- `PATCH /api/v1/attendance/update/<id>` - Update record
- `GET /api/v1/attendance/report/class/<id>` - Generate report

### Grades
- `POST /api/v1/grades/entry` - Enter grades
- `POST /api/v1/grades/bulk-upload` - CSV upload
- `GET /api/v1/grades/student/<id>` - Student grades
- `GET /api/v1/grades/class/<id>` - Class grades
- `PATCH /api/v1/grades/update/<id>` - Update grade
- `GET /api/v1/grades/report/student/<id>` - Grade report

### Messages
- `POST /api/v1/messages` - Send message
- `GET /api/v1/messages/inbox` - Get inbox
- `PATCH /api/v1/messages/<id>/read` - Mark as read

### Events
- `POST /api/v1/events` - Create event
- `GET /api/v1/events/school/<id>` - List events

## 🔒 Security Features

### Password Security
- **Argon2id** hashing (OWASP recommended)
- Minimum 8 characters, no maximum limit
- Supports passphrases
- Automatic rehashing on algorithm updates

### API Security
- JWT with short-lived access tokens (15 min)
- Refresh tokens (30 days)
- Role-Based Access Control (RBAC)
- Rate limiting (100 requests/hour default)
- CORS protection
- Security headers (HSTS, CSP, X-Frame-Options)
- SQL injection prevention (parameterized queries)

### File Upload Security
- File type validation
- Size limits (16MB default)
- Secure storage in Supabase
- Signed URLs for private access

## 🧪 Testing

```bash
# Install test dependencies
pip install pytest pytest-cov pytest-flask faker

# Run tests
pytest

# With coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_auth.py -v
```

## 📊 Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1

# View migration history
alembic history

# View current version
alembic current
```

## 🚀 Deployment

### Production Checklist

1. **Environment Variables**
```bash
FLASK_ENV=production
DEBUG=False
SECRET_KEY=<generate-secure-key>
JWT_SECRET_KEY=<generate-secure-key>
DATABASE_URL=<production-database-url>
SENTRY_DSN=<your-sentry-dsn>
```

2. **Database Setup**
```bash
# Run migrations
alembic upgrade head

# Create superadmin user (run in Python shell)
python
>>> from app import create_app
>>> from models import User, UserRole
>>> from utils.auth import AuthUtils
>>> app = create_app('production')
>>> with app.app_context():
...     admin = User(
...         email='admin@iems.com',
...         password_hash=AuthUtils.hash_password('SecureAdminPassword'),
...         role=UserRole.SUPERADMIN,
...         name='System Admin',
...         email_verified=True
...     )
...     app.db_session.add(admin)
...     app.db_session.commit()
```

3. **Security Hardening**
```bash
# Install production WSGI server
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# With process manager (recommended)
# Use systemd, supervisor, or PM2
```

### Deploy to VPS (DigitalOcean/Linode)

```bash
# SSH to server
ssh user@your-server-ip

# Install dependencies
sudo apt update
sudo apt install python3.10 python3-pip postgresql nginx

# Clone repository
git clone <your-repo>
cd backend

# Setup virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Setup systemd service
sudo nano /etc/systemd/system/iems.service
```

**iems.service**:
```ini
[Unit]
Description=I.E.M.S Flask Application
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/iems/backend
Environment="PATH=/var/www/iems/backend/venv/bin"
EnvironmentFile=/var/www/iems/backend/.env
ExecStart=/var/www/iems/backend/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 app:app

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable iems
sudo systemctl start iems
sudo systemctl status iems
```

**Nginx Configuration**:
```nginx
server {
    listen 80;
    server_name api.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Deploy to Cloud Platforms

#### Render.com
```yaml
# render.yaml
services:
  - type: web
    name: iems-api
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn -w 4 -b 0.0.0.0:$PORT app:app
    envVars:
      - key: FLASK_ENV
        value: production
      - key: DATABASE_URL
        fromDatabase:
          name: iems-db
          property: connectionString

databases:
  - name: iems-db
    plan: starter
```

#### Fly.io
```toml
# fly.toml
app = "iems-api"

[build]
  builder = "paketobuildpacks/builder:base"

[env]
  PORT = "8080"
  FLASK_ENV = "production"

[[services]]
  http_checks = []
  internal_port = 8080
  processes = ["app"]
  protocol = "tcp"

  [[services.ports]]
    force_https = true
    handlers = ["http"]
    port = 80

  [[services.ports]]
    handlers = ["tls", "http"]
    port = 443
```

## 🔗 Frontend Integration

### Update Frontend Configuration

Create `frontend/src/config.js`:
```javascript
export const API_CONFIG = {
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000/api/v1',
  timeout: 10000,
};

export const SUPABASE_CONFIG = {
  url: import.meta.env.VITE_SUPABASE_URL,
  anonKey: import.meta.env.VITE_SUPABASE_ANON_KEY,
};
```

### API Service Helper

Create `frontend/src/services/api.js`:
```javascript
import { API_CONFIG } from '../config';

class ApiService {
  constructor() {
    this.baseURL = API_CONFIG.baseURL;
    this.token = localStorage.getItem('access_token');
  }

  setToken(token) {
    this.token = token;
    localStorage.setItem('access_token', token);
  }

  clearToken() {
    this.token = null;
    localStorage.removeItem('access_token');
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    const config = {
      ...options,
      headers,
    };

    try {
      const response = await fetch(url, config);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Request failed');
      }

      return data;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  // Authentication
  async register(userData) {
    return this.request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData),
    });
  }

  async login(credentials) {
    const data = await this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
    this.setToken(data.access_token);
    return data;
  }

  async logout() {
    await this.request('/auth/logout', { method: 'POST' });
    this.clearToken();
  }

  // Students
  async getStudents(schoolId, filters = {}) {
    const params = new URLSearchParams(filters);
    return this.request(`/students/school/${schoolId}?${params}`);
  }

  async createStudent(studentData) {
    return this.request('/students', {
      method: 'POST',
      body: JSON.stringify(studentData),
    });
  }

  // Attendance
  async markAttendance(attendanceData) {
    return this.request('/attendance/mark', {
      method: 'POST',
      body: JSON.stringify(attendanceData),
    });
  }

  async getStudentAttendance(studentId, dateRange) {
    const params = new URLSearchParams(dateRange);
    return this.request(`/attendance/student/${studentId}?${params}`);
  }

  // Grades
  async enterGrades(gradesData) {
    return this.request('/grades/entry', {
      method: 'POST',
      body: JSON.stringify(gradesData),
    });
  }

  async getStudentGrades(studentId, filters = {}) {
    const params = new URLSearchParams(filters);
    return this.request(`/grades/student/${studentId}?${params}`);
  }
}

export default new ApiService();
```

### Example Usage in Frontend

```javascript
// Login Component
import api from './services/api';

async function handleLogin(email, password) {
  try {
    const response = await api.login({ email, password });
    console.log('Logged in:', response.user);
    // Redirect to dashboard
  } catch (error) {
    console.error('Login failed:', error.message);
  }
}

// Attendance Component
async function markClassAttendance(classId, date, records) {
  try {
    await api.markAttendance({
      class_id: classId,
      date: date,
      records: records
    });
    alert('Attendance marked successfully');
  } catch (error) {
    console.error('Failed to mark attendance:', error);
  }
}
```

## 📈 Monitoring & Logging

### Sentry Integration

Already configured in `app.py`. Just add your DSN:

```bash
SENTRY_DSN=https://xxx@xxx.ingest.sentry.io/xxx
```

### Custom Logging

```python
# In any module
from flask import current_app

current_app.logger.info('Info message')
current_app.logger.warning('Warning message')
current_app.logger.error('Error message')
```

### Performance Monitoring

Add middleware for request timing:

```python
# utils/middleware.py
import time
from flask import request, g

def before_request():
    g.start_time = time.time()

def after_request(response):
    if hasattr(g, 'start_time'):
        elapsed = time.time() - g.start_time
        current_app.logger.info(
            f"{request.method} {request.path} - {response.status_code} - {elapsed:.3f}s"
        )
    return response
```

## 🧰 Development Tools

### Code Quality

```bash
# Format code
black .

# Lint code
flake8 .

# Type checking
mypy .
```

### Database Tools

```bash
# Access database CLI
psql $DATABASE_URL

# View tables
\dt

# Describe table
\d users

# Query data
SELECT * FROM users LIMIT 10;
```

### API Testing with cURL

```bash
# Register
curl -X POST http://localhost:5000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123",
    "name": "Test User",
    "role": "teacher"
  }'

# Login
curl -X POST http://localhost:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123"
  }'

# Use token
TOKEN="your-access-token"
curl -X GET http://localhost:5000/api/v1/users/me \
  -H "Authorization: Bearer $TOKEN"
```

## 🐛 Troubleshooting

### Common Issues

**Database connection failed**
```bash
# Check Supabase status
# Verify DATABASE_URL is correct
# Check firewall rules
# Test connection:
psql $DATABASE_URL -c "SELECT 1"
```

**Import errors**
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

**Token errors**
```bash
# Verify JWT_SECRET_KEY is set
# Check token expiration
# Clear browser localStorage and re-login
```

## 📚 Additional Resources

- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy Docs](https://docs.sqlalchemy.org/)
- [Supabase Documentation](https://supabase.com/docs)
- [OWASP Security](https://owasp.org/www-project-top-ten/)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8725)

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License.

## 👥 Support

For issues and questions:
- GitHub Issues: [your-repo/issues]
- Email: support@iems.com
- Documentation: [your-docs-url]

---

**Built with ❤️ for Educational Excellence**