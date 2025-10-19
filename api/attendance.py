"""
Attendance Management API Blueprint
Handles bulk attendance marking and retrieval
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, date
from sqlalchemy import and_, func
import uuid

from models import Attendance, AttendanceStatus, Class, Student, Teacher, ClassEnrollment
from utils.auth import require_auth, require_roles, PermissionChecker


attendance_bp = Blueprint('attendance', __name__)


@attendance_bp.route('/mark', methods=['POST'])
@require_roles('teacher', 'proprietor', 'superadmin')
def mark_attendance():
    """
    Bulk mark attendance for a class
    POST /api/v1/attendance/mark
    Body: {
        class_id: uuid,
        date: 'YYYY-MM-DD',
        records: [{student_id: uuid, status: 'present|absent|late|excused', notes: ''}]
    }
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Validate required fields
        if not all(k in data for k in ['class_id', 'date', 'records']):
            return jsonify({'error': 'Missing required fields'}), 400
        
        class_id = data['class_id']
        attendance_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        records = data['records']
        
        # Verify class exists
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check if user has permission for this school
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized access to class'}), 403
        
        # Get teacher record
        teacher = db_session.query(Teacher).filter_by(user_id=user_id).first()
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404
        
        # Check if attendance already marked for this date
        existing = db_session.query(Attendance).filter(
            and_(
                Attendance.class_id == class_id,
                Attendance.date == attendance_date
            )
        ).first()
        
        if existing:
            return jsonify({'error': 'Attendance already marked for this date'}), 409
        
        # Create attendance records
        created_records = []
        for record in records:
            try:
                status = AttendanceStatus[record['status'].upper()]
            except KeyError:
                return jsonify({'error': f'Invalid status: {record["status"]}'}), 400
            
            # Verify student is enrolled in class
            enrollment = db_session.query(ClassEnrollment).filter(
                and_(
                    ClassEnrollment.class_id == class_id,
                    ClassEnrollment.student_id == record['student_id']
                )
            ).first()
            
            if not enrollment:
                current_app.logger.warning(
                    f"Student {record['student_id']} not enrolled in class {class_id}"
                )
                continue
            
            attendance_record = Attendance(
                id=uuid.uuid4(),
                student_id=record['student_id'],
                class_id=class_id,
                date=attendance_date,
                status=status,
                marked_by=teacher.id,
                notes=record.get('notes', ''),
                created_by=user_id
            )
            
            db_session.add(attendance_record)
            created_records.append(attendance_record)
        
        db_session.commit()
        
        # TODO: Send notifications to guardians for absences
        
        return jsonify({
            'message': 'Attendance marked successfully',
            'records_created': len(created_records),
            'date': attendance_date.isoformat()
        }), 201
        
    except ValueError as e:
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    except Exception as e:
        current_app.logger.error(f"Mark attendance error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to mark attendance', 'message': str(e)}), 500


@attendance_bp.route('/student/<student_id>', methods=['GET'])
@require_auth
def get_student_attendance(student_id):
    """
    Get attendance records for a student
    GET /api/v1/attendance/student/{student_id}?from=YYYY-MM-DD&to=YYYY-MM-DD
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check access permission
        if not PermissionChecker.can_access_student(user_id, student_id, db_session):
            return jsonify({'error': 'Unauthorized access to student'}), 403
        
        # Date filters
        from_date = request.args.get('from')
        to_date = request.args.get('to')
        
        query = db_session.query(Attendance).filter_by(student_id=student_id)
        
        if from_date:
            try:
                from_date = datetime.strptime(from_date, '%Y-%m-%d').date()
                query = query.filter(Attendance.date >= from_date)
            except ValueError:
                return jsonify({'error': 'Invalid from date format'}), 400
        
        if to_date:
            try:
                to_date = datetime.strptime(to_date, '%Y-%m-%d').date()
                query = query.filter(Attendance.date <= to_date)
            except ValueError:
                return jsonify({'error': 'Invalid to date format'}), 400
        
        records = query.order_by(Attendance.date.desc()).all()
        
        # Calculate statistics
        total_days = len(records)
        present_days = sum(1 for r in records if r.status == AttendanceStatus.PRESENT)
        absent_days = sum(1 for r in records if r.status == AttendanceStatus.ABSENT)
        late_days = sum(1 for r in records if r.status == AttendanceStatus.LATE)
        
        attendance_rate = (present_days / total_days * 100) if total_days > 0 else 0
        
        return jsonify({
            'records': [
                {
                    'id': str(r.id),
                    'date': r.date.isoformat(),
                    'status': r.status.value,
                    'notes': r.notes,
                    'class_id': str(r.class_id)
                }
                for r in records
            ],
            'statistics': {
                'total_days': total_days,
                'present_days': present_days,
                'absent_days': absent_days,
                'late_days': late_days,
                'attendance_rate': round(attendance_rate, 2)
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get student attendance error: {str(e)}")
        return jsonify({'error': 'Failed to fetch attendance'}), 500


@attendance_bp.route('/class/<class_id>', methods=['GET'])
@require_roles('teacher', 'proprietor', 'superadmin')
def get_class_attendance(class_id):
    """
    Get attendance records for a class
    GET /api/v1/attendance/class/{class_id}?date=YYYY-MM-DD
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Verify class exists
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check school access
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized access to class'}), 403
        
        # Get specific date or default to today
        date_str = request.args.get('date')
        if date_str:
            try:
                attendance_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid date format'}), 400
        else:
            attendance_date = date.today()
        
        # Get attendance records for the date
        records = db_session.query(Attendance).filter(
            and_(
                Attendance.class_id == class_id,
                Attendance.date == attendance_date
            )
        ).all()
        
        # Get all enrolled students
        enrollments = db_session.query(ClassEnrollment, Student).join(
            Student, ClassEnrollment.student_id == Student.id
        ).filter(ClassEnrollment.class_id == class_id).all()
        
        # Build response with all students and their attendance status
        students_attendance = []
        for enrollment, student in enrollments:
            attendance_record = next(
                (r for r in records if str(r.student_id) == str(student.id)),
                None
            )
            
            students_attendance.append({
                'student_id': str(student.id),
                'admission_no': student.admission_no,
                'grade_level': student.grade_level,
                'status': attendance_record.status.value if attendance_record else None,
                'notes': attendance_record.notes if attendance_record else None
            })
        
        return jsonify({
            'class_id': class_id,
            'date': attendance_date.isoformat(),
            'total_students': len(students_attendance),
            'marked': len(records),
            'students': students_attendance
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get class attendance error: {str(e)}")
        return jsonify({'error': 'Failed to fetch class attendance'}), 500


@attendance_bp.route('/update/<attendance_id>', methods=['PATCH'])
@require_roles('teacher', 'proprietor', 'superadmin')
def update_attendance(attendance_id):
    """
    Update an attendance record
    PATCH /api/v1/attendance/update/{attendance_id}
    Body: {status, notes}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        data = request.get_json()
        
        record = db_session.query(Attendance).filter_by(id=attendance_id).first()
        if not record:
            return jsonify({'error': 'Attendance record not found'}), 404
        
        # Check permission
        class_obj = db_session.query(Class).filter_by(id=record.class_id).first()
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Update fields
        if 'status' in data:
            try:
                record.status = AttendanceStatus[data['status'].upper()]
            except KeyError:
                return jsonify({'error': 'Invalid status'}), 400
        
        if 'notes' in data:
            record.notes = data['notes']
        
        record.updated_at = datetime.utcnow()
        db_session.commit()
        
        return jsonify({
            'message': 'Attendance updated successfully',
            'record': {
                'id': str(record.id),
                'status': record.status.value,
                'notes': record.notes
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Update attendance error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to update attendance'}), 500


@attendance_bp.route('/report/class/<class_id>', methods=['GET'])
@require_roles('teacher', 'proprietor', 'superadmin')
def generate_class_attendance_report(class_id):
    """
    Generate attendance report for a class
    GET /api/v1/attendance/report/class/{class_id}?from=YYYY-MM-DD&to=YYYY-MM-DD
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Verify class and permissions
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Date range
        from_date = request.args.get('from')
        to_date = request.args.get('to')
        
        if not from_date or not to_date:
            return jsonify({'error': 'from and to dates required'}), 400
        
        try:
            from_date = datetime.strptime(from_date, '%Y-%m-%d').date()
            to_date = datetime.strptime(to_date, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format'}), 400
        
        # Get all students in class
        enrollments = db_session.query(ClassEnrollment, Student).join(
            Student
        ).filter(ClassEnrollment.class_id == class_id).all()
        
        report_data = []
        for enrollment, student in enrollments:
            # Get attendance records
            records = db_session.query(Attendance).filter(
                and_(
                    Attendance.student_id == student.id,
                    Attendance.class_id == class_id,
                    Attendance.date >= from_date,
                    Attendance.date <= to_date
                )
            ).all()
            
            total = len(records)
            present = sum(1 for r in records if r.status == AttendanceStatus.PRESENT)
            absent = sum(1 for r in records if r.status == AttendanceStatus.ABSENT)
            late = sum(1 for r in records if r.status == AttendanceStatus.LATE)
            
            report_data.append({
                'student_id': str(student.id),
                'admission_no': student.admission_no,
                'grade_level': student.grade_level,
                'total_days': total,
                'present': present,
                'absent': absent,
                'late': late,
                'attendance_rate': round((present / total * 100) if total > 0 else 0, 2)
            })
        
        return jsonify({
            'class_id': class_id,
            'from_date': from_date.isoformat(),
            'to_date': to_date.isoformat(),
            'students': report_data
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Generate report error: {str(e)}")
        return jsonify({'error': 'Failed to generate report'}), 500