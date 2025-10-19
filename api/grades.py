"""
Grade Management API Blueprint
Handles grade entry, retrieval, and report generation
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
from sqlalchemy import and_
import uuid
import csv
from io import StringIO

from models import Grade, Class, Student, Teacher, ClassEnrollment
from utils.auth import require_auth, require_roles, PermissionChecker


grades_bp = Blueprint('grades', __name__)


@grades_bp.route('/entry', methods=['POST'])
@require_roles('teacher', 'proprietor', 'superadmin')
def enter_grades():
    """
    Enter grades for students
    POST /api/v1/grades/entry
    Body: {
        class_id: uuid,
        term: string,
        grades: [{
            student_id: uuid,
            subject: string,
            assessment_type: string,
            score: number,
            max_score: number,
            remarks: string
        }]
    }
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Validate required fields
        if not all(k in data for k in ['class_id', 'term', 'grades']):
            return jsonify({'error': 'Missing required fields'}), 400
        
        class_id = data['class_id']
        term = data['term']
        grades_data = data['grades']
        
        # Verify class
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Get teacher
        teacher = db_session.query(Teacher).filter_by(user_id=user_id).first()
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404
        
        # Create grade records
        created_grades = []
        for grade_data in grades_data:
            # Validate student enrollment
            enrollment = db_session.query(ClassEnrollment).filter(
                and_(
                    ClassEnrollment.class_id == class_id,
                    ClassEnrollment.student_id == grade_data['student_id']
                )
            ).first()
            
            if not enrollment:
                current_app.logger.warning(
                    f"Student {grade_data['student_id']} not enrolled in class {class_id}"
                )
                continue
            
            # Validate score
            score = grade_data.get('score', 0)
            max_score = grade_data.get('max_score', 100)
            
            if score > max_score:
                return jsonify({'error': f'Score cannot exceed max_score for student {grade_data["student_id"]}'}), 400
            
            grade = Grade(
                id=uuid.uuid4(),
                student_id=grade_data['student_id'],
                class_id=class_id,
                assessment_type=grade_data.get('assessment_type', 'exam'),
                subject=grade_data['subject'],
                score=score,
                max_score=max_score,
                term=term,
                teacher_id=teacher.id,
                remarks=grade_data.get('remarks', ''),
                created_by=user_id
            )
            
            db_session.add(grade)
            created_grades.append(grade)
        
        db_session.commit()
        
        return jsonify({
            'message': 'Grades entered successfully',
            'grades_created': len(created_grades)
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Enter grades error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to enter grades', 'message': str(e)}), 500


@grades_bp.route('/bulk-upload', methods=['POST'])
@require_roles('teacher', 'proprietor', 'superadmin')
def bulk_upload_grades():
    """
    Bulk upload grades via CSV
    POST /api/v1/grades/bulk-upload
    Form: {file: CSV, class_id, term}
    CSV Format: student_id,subject,assessment_type,score,max_score,remarks
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        class_id = request.form.get('class_id')
        term = request.form.get('term')
        
        if not class_id or not term:
            return jsonify({'error': 'class_id and term required'}), 400
        
        file = request.files['file']
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'Only CSV files allowed'}), 400
        
        # Verify class
        class_obj = db_session.query(Class).filter_by(id=class_id).first()
        if not class_obj:
            return jsonify({'error': 'Class not found'}), 404
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Get teacher
        teacher = db_session.query(Teacher).filter_by(user_id=user_id).first()
        if not teacher:
            return jsonify({'error': 'Teacher profile not found'}), 404
        
        # Parse CSV
        stream = StringIO(file.stream.read().decode("UTF8"), newline=None)
        csv_reader = csv.DictReader(stream)
        
        created_count = 0
        errors = []
        
        for row_num, row in enumerate(csv_reader, start=2):
            try:
                # Validate required fields
                required = ['student_id', 'subject', 'score', 'max_score']
                if not all(k in row for k in required):
                    errors.append(f"Row {row_num}: Missing required fields")
                    continue
                
                # Verify enrollment
                enrollment = db_session.query(ClassEnrollment).filter(
                    and_(
                        ClassEnrollment.class_id == class_id,
                        ClassEnrollment.student_id == row['student_id']
                    )
                ).first()
                
                if not enrollment:
                    errors.append(f"Row {row_num}: Student not enrolled")
                    continue
                
                grade = Grade(
                    id=uuid.uuid4(),
                    student_id=row['student_id'],
                    class_id=class_id,
                    assessment_type=row.get('assessment_type', 'exam'),
                    subject=row['subject'],
                    score=int(row['score']),
                    max_score=int(row['max_score']),
                    term=term,
                    teacher_id=teacher.id,
                    remarks=row.get('remarks', ''),
                    created_by=user_id
                )
                
                db_session.add(grade)
                created_count += 1
                
            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")
        
        db_session.commit()
        
        return jsonify({
            'message': 'Bulk upload completed',
            'grades_created': created_count,
            'errors': errors
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Bulk upload error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Bulk upload failed', 'message': str(e)}), 500


@grades_bp.route('/student/<student_id>', methods=['GET'])
@require_auth
def get_student_grades(student_id):
    """
    Get grades for a student
    GET /api/v1/grades/student/{student_id}?term=&year=
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check permission
        if not PermissionChecker.can_access_student(user_id, student_id, db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Filters
        term = request.args.get('term')
        year = request.args.get('year', type=int)
        
        query = db_session.query(Grade).filter_by(student_id=student_id)
        
        if term:
            query = query.filter_by(term=term)
        
        grades = query.order_by(Grade.created_at.desc()).all()
        
        # Group by subject
        grades_by_subject = {}
        for grade in grades:
            if grade.subject not in grades_by_subject:
                grades_by_subject[grade.subject] = []
            
            grades_by_subject[grade.subject].append({
                'id': str(grade.id),
                'assessment_type': grade.assessment_type,
                'score': grade.score,
                'max_score': grade.max_score,
                'percentage': round((grade.score / grade.max_score * 100), 2),
                'term': grade.term,
                'remarks': grade.remarks,
                'created_at': grade.created_at.isoformat()
            })
        
        # Calculate overall statistics
        total_score = sum(g.score for g in grades)
        total_max = sum(g.max_score for g in grades)
        overall_percentage = round((total_score / total_max * 100), 2) if total_max > 0 else 0
        
        return jsonify({
            'student_id': student_id,
            'grades_by_subject': grades_by_subject,
            'statistics': {
                'total_assessments': len(grades),
                'total_score': total_score,
                'total_max': total_max,
                'overall_percentage': overall_percentage
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get student grades error: {str(e)}")
        return jsonify({'error': 'Failed to fetch grades'}), 500


@grades_bp.route('/class/<class_id>', methods=['GET'])
@require_roles('teacher', 'proprietor', 'superadmin')
def get_class_grades(class_id):
    """
    Get all grades for a class
    GET /api/v1/grades/class/{class_id}?term=&subject=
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
        
        # Filters
        term = request.args.get('term')
        subject = request.args.get('subject')
        
        query = db_session.query(Grade, Student).join(Student).filter(Grade.class_id == class_id)
        
        if term:
            query = query.filter(Grade.term == term)
        
        if subject:
            query = query.filter(Grade.subject == subject)
        
        results = query.all()
        
        grades_data = [
            {
                'grade_id': str(grade.id),
                'student_id': str(student.id),
                'admission_no': student.admission_no,
                'subject': grade.subject,
                'assessment_type': grade.assessment_type,
                'score': grade.score,
                'max_score': grade.max_score,
                'percentage': round((grade.score / grade.max_score * 100), 2),
                'term': grade.term,
                'remarks': grade.remarks
            }
            for grade, student in results
        ]
        
        return jsonify({
            'class_id': class_id,
            'total_grades': len(grades_data),
            'grades': grades_data
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get class grades error: {str(e)}")
        return jsonify({'error': 'Failed to fetch class grades'}), 500


@grades_bp.route('/update/<grade_id>', methods=['PATCH'])
@require_roles('teacher', 'proprietor', 'superadmin')
def update_grade(grade_id):
    """
    Update a grade record
    PATCH /api/v1/grades/update/{grade_id}
    Body: {score, max_score, remarks}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        data = request.get_json()
        
        grade = db_session.query(Grade).filter_by(id=grade_id).first()
        if not grade:
            return jsonify({'error': 'Grade not found'}), 404
        
        # Check permission
        class_obj = db_session.query(Class).filter_by(id=grade.class_id).first()
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Update fields
        if 'score' in data:
            grade.score = data['score']
        
        if 'max_score' in data:
            grade.max_score = data['max_score']
        
        if 'remarks' in data:
            grade.remarks = data['remarks']
        
        # Validate score
        if grade.score > grade.max_score:
            return jsonify({'error': 'Score cannot exceed max_score'}), 400
        
        grade.updated_at = datetime.utcnow()
        db_session.commit()
        
        return jsonify({
            'message': 'Grade updated successfully',
            'grade': {
                'id': str(grade.id),
                'score': grade.score,
                'max_score': grade.max_score,
                'percentage': round((grade.score / grade.max_score * 100), 2)
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Update grade error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to update grade'}), 500


@grades_bp.route('/report/student/<student_id>', methods=['GET'])
@require_auth
def generate_student_report(student_id):
    """
    Generate comprehensive grade report for student
    GET /api/v1/grades/report/student/{student_id}?term=
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check permission
        if not PermissionChecker.can_access_student(user_id, student_id, db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        term = request.args.get('term')
        
        # Get student
        student = db_session.query(Student).filter_by(id=student_id).first()
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        # Get grades
        query = db_session.query(Grade).filter_by(student_id=student_id)
        if term:
            query = query.filter_by(term=term)
        
        grades = query.all()
        
        # Calculate subject-wise performance
        subject_performance = {}
        for grade in grades:
            if grade.subject not in subject_performance:
                subject_performance[grade.subject] = {
                    'assessments': [],
                    'total_score': 0,
                    'total_max': 0
                }
            
            subject_performance[grade.subject]['assessments'].append({
                'type': grade.assessment_type,
                'score': grade.score,
                'max_score': grade.max_score,
                'percentage': round((grade.score / grade.max_score * 100), 2)
            })
            
            subject_performance[grade.subject]['total_score'] += grade.score
            subject_performance[grade.subject]['total_max'] += grade.max_score
        
        # Calculate percentages
        for subject in subject_performance:
            perf = subject_performance[subject]
            perf['percentage'] = round((perf['total_score'] / perf['total_max'] * 100), 2) if perf['total_max'] > 0 else 0
        
        # Overall performance
        total_score = sum(g.score for g in grades)
        total_max = sum(g.max_score for g in grades)
        overall_percentage = round((total_score / total_max * 100), 2) if total_max > 0 else 0
        
        # Determine grade letter (customize as needed)
        def get_grade_letter(percentage):
            if percentage >= 90: return 'A+'
            elif percentage >= 80: return 'A'
            elif percentage >= 70: return 'B'
            elif percentage >= 60: return 'C'
            elif percentage >= 50: return 'D'
            else: return 'F'
        
        return jsonify({
            'student': {
                'id': str(student.id),
                'admission_no': student.admission_no,
                'grade_level': student.grade_level
            },
            'term': term,
            'subject_performance': subject_performance,
            'overall': {
                'total_score': total_score,
                'total_max': total_max,
                'percentage': overall_percentage,
                'grade': get_grade_letter(overall_percentage)
            },
            'generated_at': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Generate report error: {str(e)}")
        return jsonify({'error': 'Failed to generate report'}), 500


@grades_bp.route('/delete/<grade_id>', methods=['DELETE'])
@require_roles('proprietor', 'superadmin')
def delete_grade(grade_id):
    """
    Delete a grade record (admin only)
    DELETE /api/v1/grades/delete/{grade_id}
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        grade = db_session.query(Grade).filter_by(id=grade_id).first()
        if not grade:
            return jsonify({'error': 'Grade not found'}), 404
        
        # Check permission
        class_obj = db_session.query(Class).filter_by(id=grade.class_id).first()
        if not PermissionChecker.can_access_school(user_id, str(class_obj.school_id), db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        db_session.delete(grade)
        db_session.commit()
        
        return jsonify({'message': 'Grade deleted successfully'}), 200
        
    except Exception as e:
        current_app.logger.error(f"Delete grade error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to delete grade'}), 500