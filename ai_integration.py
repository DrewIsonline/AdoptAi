from flask_jwt_extended import jwt_required, get_jwt_identity
import openai
import json
import time
from datetime import datetime

from src.models.database import db
from src.models.user import User
from src.models.bot import Bot
from src.models.security import AuditLog

ai_integration_bp = Blueprint('ai_integration', __name__)

# AI Provider configurations
AI_PROVIDERS = {
    'openai': {
        'models': [
            'gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo',
            'gpt-4o', 'gpt-4o-mini'
