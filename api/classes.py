"""
Class Management API Blueprint
Handles class creation, timetables, and enrollments
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, time
from sqlalchemy import and_
import uuid

from models import Class, ClassEnrollment, Timetable, Student, Teacher, School
from utils.auth import require_auth, require_roles, PermissionChecker


classes_bp = Blueprint('classes', __name__)


@classes_bp.route('/', methods=['POST'])
@require_roles('proprietor', 'superadmin')
def create_class():
    """
    Create new class
    POST /api/v1/classes
    Body: {school_id, name, code, year, term}
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        required_fields = ['school_id', 'name', 'code', 'year', 'term']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        school_id = data['school_id']
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, school_id, db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Check if class code already exists
        existing = db_session.query(Class).filter_by(
            school_id=school_id,
            code=data['code'],
            year=data['year'],
            term=data['term']
        ).first()
        
        if existing:
            return jsonify({'error': 'Class with this code already exists for the term'}), 409
        
        new_class = Class(
            id=uuid.uuid4(),
            school_id=school_id,
            name=data['name'],
            code=data['code'],
            year=data['year'],
            term=data['term'],
            created_by=user_id
        )
        
        db_session.add(new_class)
        db_session.commit()
        
        return jsonify({
            'message': 'Class created successfully',
            'class': {
                'id': str(new_class.id),
                'name': new_class.name,
                'code': new_class.code,
                'year': new_class.year,
                'term': new_class.term
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Create class error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to create class'}), 500


@classes_bp.route('/<class_id>', methods=['GET'])
@require_auth
def get_class(class_id):
    """
    Get class details
    GET /api/v1/classes/{class_id}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Get enrollment count
        enrollment_count = db_session.query(ClassEnrollment).filter_by(class_id=class_id).count()
        
        return jsonify({
            'class': {
                'id': str(class_obj.id),
                'name': class_obj.name,
                'code': class_obj.code,
                'year': class_obj.year,
                'term': class_obj.term,
                'school_id': str(class_obj.school_id),
                'enrollment_count': enrollment_count,
                'created_at': class_obj.created_at.isoformat()
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get class error: {str(e)}")
        return jsonify({'error': 'Failed to fetch class'}), 500


@classes_bp.route('/<class_id>/enroll', methods=['POST'])
@require_roles('proprietor', 'teacher', 'superadmin')
def enroll_student(class_id):
    """
    Enroll student in class
    POST /api/v1/classes/{class_id}/enroll
    Body: {student_id}
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        student_id = data.get('student_id')
        if not student_id:
            return jsonify({'error': 'student_id required'}), 400
        
        # Verify class
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Verify student exists and belongs to same school
        student = db_session.query(Student).filter_by(id=student_id).first()
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        if str(student.school_id) != str(class_obj.school_id):
            return jsonify({'error': 'Student belongs to different school'}), 400
        
        # Check if already enrolled
        existing = db_session.query(ClassEnrollment).filter_by(
            class_id=class_id,
            student_id=student_id
        ).first()
        
        if existing:
            return jsonify({'error': 'Student already enrolled in this class'}), 409
        
        enrollment = ClassEnrollment(
            id=uuid.uuid4(),
            class_id=class_id,
            student_id=student_id,
            enrolled_on=datetime.utcnow().date(),
            created_by=user_id
        )
        
        db_session.add(enrollment)
        db_session.commit()
        
        return jsonify({
            'message': 'Student enrolled successfully',
            'enrollment': {
                'id': str(enrollment.id),
                'class_id': class_id,
                'student_id': student_id,
                'enrolled_on': enrollment.enrolled_on.isoformat()
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Enroll student error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to enroll student'}), 500


@classes_bp.route('/<class_id>/students', methods=['GET'])
@require_auth
def get_class_students(class_id):
    """
    Get all students in a class
    GET /api/v1/classes/{class_id}/students
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Verify class
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Get enrollments with student details
        enrollments = db_session.query(ClassEnrollment, Student).join(
            Student
        ).filter(ClassEnrollment.class_id == class_id).all()
        
        students = [
            {
                'enrollment_id': str(enrollment.id),
                'student_id': str(student.id),
                'admission_no': student.admission_no,
                'grade_level': student.grade_level,
                'status': student.status.value,
                'enrolled_on': enrollment.enrolled_on.isoformat()
            }
            for enrollment, student in enrollments
        ]
        
        return jsonify({
            'class_id': class_id,
            'total_students': len(students),
            'students': students
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get class students error: {str(e)}")
        return jsonify({'error': 'Failed to fetch students'}), 500


@classes_bp.route('/<class_id>/timetable', methods=['POST'])
@require_roles('proprietor', 'teacher', 'superadmin')
def create_timetable_entry(class_id):
    """
    Create timetable entry for class
    POST /api/v1/classes/{class_id}/timetable
    Body: {weekday, start_time, end_time, teacher_id, subject}
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        required_fields = ['weekday', 'start_time', 'end_time', 'subject']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Verify class
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Parse times
        try:
            start_time = datetime.strptime(data['start_time'], '%H:%M').time()
            end_time = datetime.strptime(data['end_time'], '%H:%M').time()
        except ValueError:
            return jsonify({'error': 'Invalid time format. Use HH:MM'}), 400
        
        # Validate weekday
        weekday = data['weekday']
        if not 0 <= weekday <= 6:
            return jsonify({'error': 'Weekday must be between 0 (Monday) and 6 (Sunday)'}), 400
        
        # Check for conflicts
        conflict = db_session.query(Timetable).filter(
            and_(
                Timetable.class_id == class_id,
                Timetable.weekday == weekday,
                Timetable.start_time < end_time,
                Timetable.end_time > start_time
            )
        ).first()
        
        if conflict:
            return jsonify({'error': 'Time slot conflicts with existing entry'}), 409
        
        timetable_entry = Timetable(
            id=uuid.uuid4(),
            class_id=class_id,
            weekday=weekday,
            start_time=start_time,
            end_time=end_time,
            teacher_id=data.get('teacher_id'),
            subject=data['subject'],
            created_by=user_id
        )
        
        db_session.add(timetable_entry)
        db_session.commit()
        
        return jsonify({
            'message': 'Timetable entry created',
            'entry': {
                'id': str(timetable_entry.id),
                'weekday': timetable_entry.weekday,
                'start_time': timetable_entry.start_time.strftime('%H:%M'),
                'end_time': timetable_entry.end_time.strftime('%H:%M'),
                'subject': timetable_entry.subject
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Create timetable error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to create timetable entry'}), 500


@classes_bp.route('/<class_id>/timetable', methods=['GET'])
@require_auth
def get_class_timetable(class_id):
    """
    Get timetable for class
    GET /api/v1/classes/{class_id}/timetable
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Verify class
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        entries = db_session.query(Timetable, Teacher).outerjoin(
            Teacher, Timetable.teacher_id == Teacher.id
        ).filter(Timetable.class_id == class_id).order_by(
            Timetable.weekday, Timetable.start_time
        ).all()
        
        # Group by weekday
        timetable_data = {}
        weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        for entry, teacher in entries:
            day_name = weekdays[entry.weekday]
            if day_name not in timetable_data:
                timetable_data[day_name] = []
            
            timetable_data[day_name].append({
                'id': str(entry.id),
                'start_time': entry.start_time.strftime('%H:%M'),
                'end_time': entry.end_time.strftime('%H:%M'),
                'subject': entry.subject,
                'teacher_id': str(teacher.id) if teacher else None,
                'teacher_name': teacher.user.name if teacher else None
            })
        
        return jsonify({
            'class_id': class_id,
            'timetable': timetable_data
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get timetable error: {str(e)}")
        return jsonify({'error': 'Failed to fetch timetable'}), 500


@classes_bp.route('/school/<school_id>', methods=['GET'])
@require_auth
def list_classes_by_school(school_id):
    """
    List all classes in a school
    GET /api/v1/classes/school/{school_id}?year=2024&term=Term1
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, school_id, db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Filters
        year = request.args.get('year', type=int)
        term = request.args.get('term')
        
        query = db_session.query(Class).filter_by(school_id=school_id)
        
        if year:
            query = query.filter_by(year=year)
        
        if term:
            query = query.filter_by(term=term)
        
        classes = query.all()
        
        # Get enrollment counts
        classes_data = []
        for class_obj in classes:
            enrollment_count = db_session.query(ClassEnrollment).filter_by(
                class_id=class_obj.id
            ).count()
            
            classes_data.append({
                'id': str(class_obj.id),
                'name': class_obj.name,
                'code': class_obj.code,
                'year': class_obj.year,
                'term': class_obj.term,
                'enrollment_count': enrollment_count
            })
        
        return jsonify({
            'school_id': school_id,
            'total_classes': len(classes_data),
            'classes': classes_data
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"List classes error: {str(e)}")
        return jsonify({'error': 'Failed to list classes'}), 500