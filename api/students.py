"""
Student Management API Blueprint
Handles student enrollment, profile management
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
import uuid

from models import Student, StudentStatus, School
from utils.auth import require_auth, require_roles, PermissionChecker
from utils.supabase_client import SupabaseStorage


students_bp = Blueprint('students', __name__)


@students_bp.route('/', methods=['POST'])
@require_roles('proprietor', 'superadmin')
def create_student():
    """
    Enroll new student
    POST /api/v1/students
    Body: {school_id, admission_no, name, dob, guardian_info, health_info, grade_level}
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        
        # Validate required fields
        required_fields = ['school_id', 'admission_no', 'grade_level']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        school_id = data['school_id']
        
        # Check school access
        db_session = current_app.db_session
        if not PermissionChecker.can_access_school(user_id, school_id, db_session):
            return jsonify({'error': 'Unauthorized access to school'}), 403
        
        # Check if admission number already exists
        existing = db_session.query(Student).filter_by(
            school_id=school_id,
            admission_no=data['admission_no']
        ).first()
        
        if existing:
            return jsonify({'error': 'Admission number already exists'}), 409
        
        # Parse date of birth
        dob = None
        if data.get('dob'):
            try:
                dob = datetime.strptime(data['dob'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        # Create student
        new_student = Student(
            id=uuid.uuid4(),
            school_id=school_id,
            admission_no=data['admission_no'],
            dob=dob,
            guardian_info=data.get('guardian_info', {}),
            health_info=data.get('health_info', {}),
            grade_level=data['grade_level'],
            status=StudentStatus.ACTIVE,
            created_by=user_id
        )
        
        db_session.add(new_student)
        db_session.commit()
        
        return jsonify({
            'message': 'Student enrolled successfully',
            'student': {
                'id': str(new_student.id),
                'admission_no': new_student.admission_no,
                'grade_level': new_student.grade_level,
                'status': new_student.status.value,
                'created_at': new_student.created_at.isoformat()
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Student creation error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to enroll student', 'message': str(e)}), 500


@students_bp.route('/<student_id>', methods=['GET'])
@require_auth
def get_student(student_id):
    """
    Get student details
    GET /api/v1/students/{student_id}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check access permission
        if not PermissionChecker.can_access_student(user_id, student_id, db_session):
            return jsonify({'error': 'Unauthorized access to student'}), 403
        
        student = db_session.query(Student).filter_by(id=student_id).first()
        
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        return jsonify({
            'student': {
                'id': str(student.id),
                'admission_no': student.admission_no,
                'dob': student.dob.isoformat() if student.dob else None,
                'guardian_info': student.guardian_info,
                'health_info': student.health_info,
                'grade_level': student.grade_level,
                'status': student.status.value,
                'school_id': str(student.school_id),
                'created_at': student.created_at.isoformat()
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get student error: {str(e)}")
        return jsonify({'error': 'Failed to fetch student'}), 500


@students_bp.route('/<student_id>', methods=['PATCH'])
@require_roles('proprietor', 'teacher', 'superadmin')
def update_student(student_id):
    """
    Update student details
    PATCH /api/v1/students/{student_id}
    Body: {grade_level, guardian_info, health_info, status}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check access permission
        if not PermissionChecker.can_access_student(user_id, student_id, db_session):
            return jsonify({'error': 'Unauthorized access to student'}), 403
        
        student = db_session.query(Student).filter_by(id=student_id).first()
        
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        data = request.get_json()
        
        # Update allowed fields
        if 'grade_level' in data:
            student.grade_level = data['grade_level']
        
        if 'guardian_info' in data:
            student.guardian_info = data['guardian_info']
        
        if 'health_info' in data:
            student.health_info = data['health_info']
        
        if 'status' in data:
            try:
                student.status = StudentStatus[data['status'].upper()]
            except KeyError:
                return jsonify({'error': 'Invalid status'}), 400
        
        student.updated_at = datetime.utcnow()
        db_session.commit()
        
        return jsonify({
            'message': 'Student updated successfully',
            'student': {
                'id': str(student.id),
                'grade_level': student.grade_level,
                'status': student.status.value,
                'updated_at': student.updated_at.isoformat()
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Update student error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to update student'}), 500


@students_bp.route('/<student_id>/upload-document', methods=['POST'])
@require_roles('proprietor', 'teacher', 'superadmin')
def upload_student_document(student_id):
    """
    Upload student document
    POST /api/v1/students/{student_id}/upload-document
    Form: {file, document_type}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check access permission
        if not PermissionChecker.can_access_student(user_id, student_id, db_session):
            return jsonify({'error': 'Unauthorized access to student'}), 403
        
        student = db_session.query(Student).filter_by(id=student_id).first()
        
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        # Check if file upload is enabled
        if not current_app.config.get('ENABLE_FILE_UPLOAD'):
            return jsonify({'error': 'File upload is disabled'}), 403
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        document_type = request.form.get('document_type', 'general')
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file extension
        allowed_extensions = current_app.config['ALLOWED_EXTENSIONS']
        file_extension = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_extension not in allowed_extensions:
            return jsonify({'error': f'File type not allowed. Allowed: {", ".join(allowed_extensions)}'}), 400
        
        # Upload to Supabase Storage
        file_data = file.read()
        result = SupabaseStorage.upload_student_document(
            str(student_id),
            document_type,
            file_data,
            file.filename
        )
        
        if not result['success']:
            return jsonify({'error': 'File upload failed', 'message': result['error']}), 500
        
        return jsonify({
            'message': 'Document uploaded successfully',
            'file': {
                'path': result['path'],
                'url': result['url'],
                'document_type': document_type
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Document upload error: {str(e)}")
        return jsonify({'error': 'Failed to upload document'}), 500


@students_bp.route('/school/<school_id>', methods=['GET'])
@require_auth
def list_students_by_school(school_id):
    """
    List all students in a school
    GET /api/v1/students/school/{school_id}?status=active&page=1&per_page=20
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check school access
        if not PermissionChecker.can_access_school(user_id, school_id, db_session):
            return jsonify({'error': 'Unauthorized access to school'}), 403
        
        # Pagination
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        # Filters
        status = request.args.get('status')
        grade_level = request.args.get('grade_level')
        
        query = db_session.query(Student).filter_by(school_id=school_id)
        
        if status:
            try:
                query = query.filter_by(status=StudentStatus[status.upper()])
            except KeyError:
                return jsonify({'error': 'Invalid status'}), 400
        
        if grade_level:
            query = query.filter_by(grade_level=grade_level)
        
        # Execute query with pagination
        total = query.count()
        students = query.offset((page - 1) * per_page).limit(per_page).all()
        
        return jsonify({
            'students': [
                {
                    'id': str(s.id),
                    'admission_no': s.admission_no,
                    'grade_level': s.grade_level,
                    'status': s.status.value,
                    'created_at': s.created_at.isoformat()
                }
                for s in students
            ],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"List students error: {str(e)}")
        return jsonify({'error': 'Failed to list students'}), 500