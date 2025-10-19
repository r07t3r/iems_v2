"""
School Management API Blueprint
"""
from flask import Blueprint, request, jsonify, current_app
import uuid

from models import School
from utils.auth import require_auth, require_roles


schools_bp = Blueprint('schools', __name__)


@schools_bp.route('/', methods=['POST'])
@require_roles('proprietor', 'superadmin')
def create_school():
    """
    Create new school
    POST /api/v1/schools
    Body: {name, address, config}
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        if 'name' not in data:
            return jsonify({'error': 'School name required'}), 400
        
        new_school = School(
            id=uuid.uuid4(),
            name=data['name'],
            address=data.get('address', ''),
            proprietor_user_id=user_id,
            config=data.get('config', {}),
            created_by=user_id
        )
        
        db_session.add(new_school)
        db_session.commit()
        
        return jsonify({
            'message': 'School created successfully',
            'school': {
                'id': str(new_school.id),
                'name': new_school.name,
                'address': new_school.address
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Create school error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to create school'}), 500


@schools_bp.route('/<school_id>', methods=['GET'])
@require_auth
def get_school(school_id):
    """Get school details"""
    try:
        db_session = current_app.db_session
        school = db_session.query(School).filter_by(id=school_id).first()
        
        if not school:
            return jsonify({'error': 'School not found'}), 404
        
        return jsonify({
            'school': {
                'id': str(school.id),
                'name': school.name,
                'address': school.address,
                'config': school.config,
                'created_at': school.created_at.isoformat()
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get school error: {str(e)}")
        return jsonify({'error': 'Failed to fetch school'}), 500