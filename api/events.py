"""
Events/Calendar API Blueprint
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
import uuid

from models import Event
from utils.auth import require_auth, require_roles, PermissionChecker


events_bp = Blueprint('events', __name__)


@events_bp.route('/', methods=['POST'])
@require_roles('proprietor', 'teacher', 'superadmin')
def create_event():
    """
    Create event
    POST /api/v1/events
    Body: {school_id, title, description, start_datetime, end_datetime, visibility}
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        required_fields = ['school_id', 'title', 'start_datetime', 'end_datetime']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        school_id = data['school_id']
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, school_id, db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Parse datetimes
        try:
            start_datetime = datetime.fromisoformat(data['start_datetime'].replace('Z', '+00:00'))
            end_datetime = datetime.fromisoformat(data['end_datetime'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid datetime format. Use ISO 8601'}), 400
        
        event = Event(
            id=uuid.uuid4(),
            school_id=school_id,
            title=data['title'],
            description=data.get('description', ''),
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            visibility=data.get('visibility', 'school'),
            metadata=data.get('metadata', {}),
            created_by=user_id
        )
        
        db_session.add(event)
        db_session.commit()
        
        return jsonify({
            'message': 'Event created successfully',
            'event': {
                'id': str(event.id),
                'title': event.title,
                'start_datetime': event.start_datetime.isoformat(),
                'end_datetime': event.end_datetime.isoformat()
            }
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Create event error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to create event'}), 500


@events_bp.route('/school/<school_id>', methods=['GET'])
@require_auth
def list_events(school_id):
    """
    List events for school
    GET /api/v1/events/school/{school_id}?from=&to=
    """
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        # Check permission
        if not PermissionChecker.can_access_school(user_id, school_id, db_session):
            return jsonify({'error': 'Unauthorized'}), 403
        
        query = db_session.query(Event).filter_by(school_id=school_id)
        
        # Date filters
        from_date = request.args.get('from')
        to_date = request.args.get('to')
        
        if from_date:
            try:
                from_dt = datetime.fromisoformat(from_date.replace('Z', '+00:00'))
                query = query.filter(Event.start_datetime >= from_dt)
            except ValueError:
                return jsonify({'error': 'Invalid from date'}), 400
        
        if to_date:
            try:
                to_dt = datetime.fromisoformat(to_date.replace('Z', '+00:00'))
                query = query.filter(Event.end_datetime <= to_dt)
            except ValueError:
                return jsonify({'error': 'Invalid to date'}), 400
        
        events = query.order_by(Event.start_datetime).all()
        
        return jsonify({
            'events': [
                {
                    'id': str(e.id),
                    'title': e.title,
                    'description': e.description,
                    'start_datetime': e.start_datetime.isoformat(),
                    'end_datetime': e.end_datetime.isoformat(),
                    'visibility': e.visibility
                }
                for e in events
            ]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"List events error: {str(e)}")
        return jsonify({'error': 'Failed to list events'}), 500