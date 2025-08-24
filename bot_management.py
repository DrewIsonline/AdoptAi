from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
import json
import uuid

from src.models.database import db
from src.models.user import User
from src.models.bot import Bot
from src.models.marketplace import MarketplaceListing
from src.models.security import AuditLog

bot_management_bp = Blueprint('bot_management', __name__)

def log_bot_event(user_id, action, bot_id=None, status='success', error_message=None, details=None):
    """Log bot management events"""
    AuditLog.log_action(
        user_id=user_id,
        action=action,
        resource_type='bot',
