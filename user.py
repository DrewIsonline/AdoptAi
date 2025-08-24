from src.models.database import db, BaseModel
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

class User(BaseModel):
    __tablename__ = 'users'
    
    # Basic Information
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Profile Information
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    display_name = db.Column(db.String(100))
    bio = db.Column(db.Text)
    avatar_url = db.Column(db.String(255))
    website_url = db.Column(db.String(255))
    
    # Account Status
    user_type = db.Column(db.String(20), default='user')  # user, creator, admin, enterprise
    subscription_tier = db.Column(db.String(20), default='free')  # free, pro, enterprise
    is_verified = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    is_creator = db.Column(db.Boolean, default=False)
    
    # Security
    email_verified = db.Column(db.Boolean, default=False)
    phone_number = db.Column(db.String(20))
    phone_verified = db.Column(db.Boolean, default=False)
    two_factor_enabled = db.Column(db.Boolean, default=False)
    
    # Subscription Information
    stripe_customer_id = db.Column(db.String(100))
    subscription_id = db.Column(db.String(100))
    subscription_status = db.Column(db.String(20))  # active, canceled, past_due, etc.
    subscription_start_date = db.Column(db.DateTime)
    subscription_end_date = db.Column(db.DateTime)
    
    # Usage Tracking
    last_login = db.Column(db.DateTime)
    login_count = db.Column(db.Integer, default=0)
    api_calls_count = db.Column(db.Integer, default=0)
    storage_used = db.Column(db.BigInteger, default=0)  # in bytes
    
    # Preferences
    preferences = db.Column(db.Text)  # JSON string for user preferences
    notification_settings = db.Column(db.Text)  # JSON string for notification preferences
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.display_name:
            self.display_name = self.username
        if not self.preferences:
            self.preferences = json.dumps({
                'theme': 'light',
                'language': 'en',
                'timezone': 'UTC',
                'email_notifications': True,
                'push_notifications': True
            })
        if not self.notification_settings:
            self.notification_settings = json.dumps({
                'new_bot_published': True,
                'workflow_completed': True,
                'security_alerts': True,
                'marketing_emails': False
            })
    
    def set_password(self, password):
        """Set password hash"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against hash"""
        return check_password_hash(self.password_hash, password)
    
    def get_preferences(self):
        """Get user preferences as dict"""
        try:
            return json.loads(self.preferences) if self.preferences else {}
        except:
            return {}
    
    def set_preferences(self, prefs_dict):
        """Set user preferences from dict"""
        self.preferences = json.dumps(prefs_dict)
    
    def get_notification_settings(self):
        """Get notification settings as dict"""
        try:
            return json.loads(self.notification_settings) if self.notification_settings else {}
        except:
            return {}
    
    def set_notification_settings(self, settings_dict):
        """Set notification settings from dict"""
        self.notification_settings = json.dumps(settings_dict)
    
    def update_last_login(self):
        """Update last login timestamp and increment login count"""
        self.last_login = datetime.utcnow()
        self.login_count += 1
        db.session.commit()
    
    def increment_api_calls(self, count=1):
        """Increment API calls counter"""
        self.api_calls_count += count
        db.session.commit()
    
    def get_subscription_limits(self):
        """Get subscription tier limits"""
        limits = {
            'free': {
                'max_bots': 3,
                'max_workflows': 5,
                'max_api_calls_per_month': 1000,
                'max_storage_mb': 100,
                'marketplace_publishing': False,
                'priority_support': False,
                'advanced_analytics': False
            },
            'pro': {
                'max_bots': 25,
                'max_workflows': 50,
                'max_api_calls_per_month': 10000,
                'max_storage_mb': 1000,
                'marketplace_publishing': True,
                'priority_support': True,
                'advanced_analytics': True
            },
            'enterprise': {
                'max_bots': -1,  # unlimited
                'max_workflows': -1,  # unlimited
                'max_api_calls_per_month': -1,  # unlimited
                'max_storage_mb': -1,  # unlimited
                'marketplace_publishing': True,
                'priority_support': True,
                'advanced_analytics': True,
                'custom_integrations': True,
                'dedicated_support': True
            }
        }
        return limits.get(self.subscription_tier, limits['free'])
    
    def can_create_bot(self):
        """Check if user can create more bots"""
        limits = self.get_subscription_limits()
        if limits['max_bots'] == -1:
            return True
        return len([b for b in self.bots if hasattr(self, 'bots')]) < limits['max_bots']
    
    def can_create_workflow(self):
        """Check if user can create more workflows"""
        limits = self.get_subscription_limits()
        if limits['max_workflows'] == -1:
            return True
        return len([w for w in self.workflows if hasattr(self, 'workflows')]) < limits['max_workflows']
    
    def can_publish_to_marketplace(self):
        """Check if user can publish to marketplace"""
        limits = self.get_subscription_limits()
        return limits.get('marketplace_publishing', False)
    
    def to_dict(self, include_sensitive=False):
        """Convert user to dictionary"""
        data = super().to_dict()
        
        # Remove sensitive information unless explicitly requested
        if not include_sensitive:
            data.pop('password_hash', None)
            data.pop('stripe_customer_id', None)
            data.pop('subscription_id', None)
        
        # Add computed fields
        data['full_name'] = f"{self.first_name or ''} {self.last_name or ''}".strip()
        data['subscription_limits'] = self.get_subscription_limits()
        data['preferences'] = self.get_preferences()
        data['notification_settings'] = self.get_notification_settings()
        
        return data
    
    def __repr__(self):
        return f'<User {self.username}>'

