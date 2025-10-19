"""
Messaging API Blueprint
"""
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
import uuid

from models import Message, User
from utils.auth import require_auth


messages_bp = Blueprint('messages', __name__)


@messages_bp.route('/', methods=['POST'])
@require_auth
def send_message():
    """
    Send message
    POST /api/v1/messages
    Body: {recipient_id, recipient_type, content, metadata}
    """
    try:
        data = request.get_json()
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        required_fields = ['recipient_type', 'content']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        message = Message(
            id=uuid.uuid4(),
            sender_id=user_id,
            recipient_id=data.get('recipient_id'),
            recipient_type=data['recipient_type'],
            content=data['content'],
            metadata=data.get('metadata', {}),
            created_by=user_id
        )
        
        db_session.add(message)
        db_session.commit()
        
        # TODO: Send push notification
        
        return jsonify({
            'message': 'Message sent successfully',
            'message_id': str(message.id)
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Send message error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to send message'}), 500


@messages_bp.route('/inbox', methods=['GET'])
@require_auth
def get_inbox():
    """Get user's inbox"""
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        query = db_session.query(Message, User).join(
            User, Message.sender_id == User.id
        ).filter(Message.recipient_id == user_id)
        
        total = query.count()
        messages = query.order_by(Message.created_at.desc()).offset(
            (page - 1) * per_page
        ).limit(per_page).all()
        
        return jsonify({
            'messages': [
                {
                    'id': str(msg.id),
                    'sender': {
                        'id': str(sender.id),
                        'name': sender.name,
                        'avatar_url': sender.avatar_url
                    },
                    'content': msg.content,
                    'read': msg.read,
                    'created_at': msg.created_at.isoformat()
                }
                for msg, sender in messages
            ],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get inbox error: {str(e)}")
        return jsonify({'error': 'Failed to fetch inbox'}), 500


@messages_bp.route('/<message_id>/read', methods=['PATCH'])
@require_auth
def mark_as_read(message_id):
    """Mark message as read"""
    try:
        user_id = request.current_user['user_id']
        db_session = current_app.db_session
        
        message = db_session.query(Message).filter_by(
            id=message_id,
            recipient_id=user_id
        ).first()
        
        if not message:
            return jsonify({'error': 'Message not found'}), 404
        
        message.read = True
        message.delivered_at = datetime.utcnow()
        db_session.commit()
        
        return jsonify({'message': 'Marked as read'}), 200
        
    except Exception as e:
        current_app.logger.error(f"Mark read error: {str(e)}")
        db_session.rollback()
        return jsonify({'error': 'Failed to mark as read'}), 500