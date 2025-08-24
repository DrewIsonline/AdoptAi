from src.models.database import db, BaseModel
from datetime import datetime
import json

class AuditLog(BaseModel):
    __tablename__ = 'audit_logs'
    
    # User Information
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'))
    username = db.Column(db.String(80))  # Store username for deleted users
    
    # Action Information
    action = db.Column(db.String(100), nullable=False)  # login, logout, create_bot, etc.
    resource_type = db.Column(db.String(50))  # user, bot, workflow, etc.
    resource_id = db.Column(db.String(36))
    
    # Request Information
    ip_address = db.Column(db.String(45))  # IPv6 compatible
    user_agent = db.Column(db.String(500))
    request_method = db.Column(db.String(10))
    request_path = db.Column(db.String(255))
    
    # Status and Results
    status = db.Column(db.String(20), nullable=False)  # success, failure, error
    status_code = db.Column(db.Integer)
    error_message = db.Column(db.Text)
    
    # Additional Data
    details = db.Column(db.Text)  # JSON additional details
    risk_level = db.Column(db.String(20), default='low')  # low, medium, high, critical
    
    # Geolocation
    country = db.Column(db.String(2))  # ISO country code
    city = db.Column(db.String(100))
    
    # Relationships
    user = db.relationship('User', backref='audit_logs')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.details:
            self.details = json.dumps({})
    
    def get_details(self):
        """Get details as dict"""
        try:
            return json.loads(self.details) if self.details else {}
        except:
            return {}
    
    def set_details(self, details_dict):
        """Set details from dict"""
        self.details = json.dumps(details_dict)
    
    def add_detail(self, key, value):
        """Add a detail to the log"""
        details = self.get_details()
        details[key] = value
        self.set_details(details)
    
    def is_suspicious(self):
        """Check if this log entry is suspicious"""
        return self.risk_level in ['high', 'critical']
    
    def is_security_relevant(self):
        """Check if this log is security relevant"""
        security_actions = [
            'login', 'logout', 'failed_login', 'password_change',
            'email_change', 'two_factor_enable', 'two_factor_disable',
            'api_key_create', 'api_key_delete', 'permission_change'
        ]
        return self.action in security_actions
    
    @classmethod
    def log_action(cls, user_id, action, resource_type=None, resource_id=None, 
                   ip_address=None, user_agent=None, request_method=None, 
                   request_path=None, status='success', status_code=200, 
                   error_message=None, details=None, risk_level='low'):
        """Create a new audit log entry"""
        
        # Get username if user exists
        username = None
        if user_id:
            from src.models.user import User
            user = User.query.get(user_id)
            if user:
                username = user.username
        
        log_entry = cls(
            user_id=user_id,
            username=username,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            request_method=request_method,
            request_path=request_path,
            status=status,
            status_code=status_code,
            error_message=error_message,
            risk_level=risk_level
        )
        
        if details:
            log_entry.set_details(details)
        
        db.session.add(log_entry)
        db.session.commit()
        
        return log_entry
    
    def to_dict(self):
        """Convert audit log to dictionary"""
        data = super().to_dict()
        data['details'] = self.get_details()
        data['is_suspicious'] = self.is_suspicious()
        data['is_security_relevant'] = self.is_security_relevant()
        return data
    
    def __repr__(self):
        return f'<AuditLog {self.action} by {self.username}>'


class SecurityAlert(BaseModel):
    __tablename__ = 'security_alerts'
    
    # Alert Information
    alert_type = db.Column(db.String(50), nullable=False)  # suspicious_login, multiple_failures, etc.
    severity = db.Column(db.String(20), nullable=False)  # low, medium, high, critical
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    
    # User Information
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'))
    affected_users = db.Column(db.Text)  # JSON array of affected user IDs
    
    # Status
    status = db.Column(db.String(20), default='open')  # open, investigating, resolved, false_positive
    is_acknowledged = db.Column(db.Boolean, default=False)
    acknowledged_by = db.Column(db.String(36), db.ForeignKey('users.id'))
    acknowledged_at = db.Column(db.DateTime)
    
    # Resolution
    resolved_at = db.Column(db.DateTime)
    resolved_by = db.Column(db.String(36), db.ForeignKey('users.id'))
    resolution_notes = db.Column(db.Text)
    
    # Additional Data
    alert_metadata = db.Column(db.Text)  # JSON additional metadata
    source_ip = db.Column(db.String(45))
    source_country = db.Column(db.String(2))
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], backref='security_alerts')
    acknowledged_by_user = db.relationship('User', foreign_keys=[acknowledged_by])
    resolved_by_user = db.relationship('User', foreign_keys=[resolved_by])
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.affected_users:
            self.affected_users = json.dumps([])
        if not self.metadata:
            self.metadata = json.dumps({})
    
    def get_affected_users(self):
        """Get affected users as list"""
        try:
            return json.loads(self.affected_users) if self.affected_users else []
        except:
            return []
    
    def set_affected_users(self, user_ids_list):
        """Set affected users from list"""
        self.affected_users = json.dumps(user_ids_list)
    
    def add_affected_user(self, user_id):
        """Add user to affected users list"""
        affected = self.get_affected_users()
        if user_id not in affected:
            affected.append(user_id)
            self.set_affected_users(affected)
    
    def get_metadata(self):
        """Get metadata as dict"""
        try:
            return json.loads(self.metadata) if self.metadata else {}
        except:
            return {}
    
    def set_metadata(self, metadata_dict):
        """Set metadata from dict"""
        self.metadata = json.dumps(metadata_dict)
    
    def acknowledge(self, user_id):
        """Acknowledge the alert"""
        self.is_acknowledged = True
        self.acknowledged_by = user_id
        self.acknowledged_at = datetime.utcnow()
        db.session.commit()
    
    def resolve(self, user_id, resolution_notes=None):
        """Resolve the alert"""
        self.status = 'resolved'
        self.resolved_by = user_id
        self.resolved_at = datetime.utcnow()
        if resolution_notes:
            self.resolution_notes = resolution_notes
        db.session.commit()
    
    def mark_false_positive(self, user_id, notes=None):
        """Mark alert as false positive"""
        self.status = 'false_positive'
        self.resolved_by = user_id
        self.resolved_at = datetime.utcnow()
        if notes:
            self.resolution_notes = notes
        db.session.commit()
    
    def is_critical(self):
        """Check if alert is critical"""
        return self.severity == 'critical'
    
    def is_open(self):
        """Check if alert is still open"""
        return self.status == 'open'
    
    def get_age_hours(self):
        """Get alert age in hours"""
        delta = datetime.utcnow() - self.created_at
        return delta.total_seconds() / 3600
    
    @classmethod
    def create_alert(cls, alert_type, severity, title, description, 
                     user_id=None, source_ip=None, metadata=None):
        """Create a new security alert"""
        alert = cls(
            alert_type=alert_type,
            severity=severity,
            title=title,
            description=description,
            user_id=user_id,
            source_ip=source_ip
        )
        
        if metadata:
            alert.set_metadata(metadata)
        
        if user_id:
            alert.add_affected_user(user_id)
        
        db.session.add(alert)
        db.session.commit()
        
        return alert
    
    def to_dict(self):
        """Convert security alert to dictionary"""
        data = super().to_dict()
        data['affected_users'] = self.get_affected_users()
        data['metadata'] = self.get_metadata()
        data['is_critical'] = self.is_critical()
        data['is_open'] = self.is_open()
        data['age_hours'] = self.get_age_hours()
        return data
    
    def __repr__(self):
        return f'<SecurityAlert {self.alert_type} - {self.severity}>'


class APIKey(BaseModel):
    __tablename__ = 'api_keys'
    
    # Key Information
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    key_hash = db.Column(db.String(255), nullable=False, unique=True)
    key_prefix = db.Column(db.String(10), nullable=False)  # First few chars for identification
    
    # Permissions
    permissions = db.Column(db.Text)  # JSON array of permissions
    scopes = db.Column(db.Text)  # JSON array of scopes (read, write, admin)
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    is_revoked = db.Column(db.Boolean, default=False)
    revoked_at = db.Column(db.DateTime)
    revoked_reason = db.Column(db.String(255))
    
    # Usage Tracking
    last_used = db.Column(db.DateTime)
    usage_count = db.Column(db.Integer, default=0)
    
    # Expiration
    expires_at = db.Column(db.DateTime)
    
    # Rate Limiting
    rate_limit_per_hour = db.Column(db.Integer, default=1000)
    rate_limit_per_day = db.Column(db.Integer, default=10000)
    
    # Relationships
    user = db.relationship('User', backref='api_keys')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.permissions:
            self.permissions = json.dumps(['read'])
        if not self.scopes:
            self.scopes = json.dumps(['bots', 'workflows'])
    
    def get_permissions(self):
        """Get permissions as list"""
        try:
            return json.loads(self.permissions) if self.permissions else []
        except:
            return []
    
    def set_permissions(self, permissions_list):
        """Set permissions from list"""
        self.permissions = json.dumps(permissions_list)
    
    def get_scopes(self):
        """Get scopes as list"""
        try:
            return json.loads(self.scopes) if self.scopes else []
        except:
            return []
    
    def set_scopes(self, scopes_list):
        """Set scopes from list"""
        self.scopes = json.dumps(scopes_list)
    
    def has_permission(self, permission):
        """Check if key has specific permission"""
        return permission in self.get_permissions()
    
    def has_scope(self, scope):
        """Check if key has specific scope"""
        return scope in self.get_scopes()
    
    def is_valid(self):
        """Check if API key is valid for use"""
        if not self.is_active or self.is_revoked:
            return False
        
        if self.expires_at and self.expires_at < datetime.utcnow():
            return False
        
        return True
    
    def record_usage(self):
        """Record API key usage"""
        self.usage_count += 1
        self.last_used = datetime.utcnow()
        db.session.commit()
    
    def revoke(self, reason=None):
        """Revoke the API key"""
        self.is_revoked = True
        self.revoked_at = datetime.utcnow()
        if reason:
            self.revoked_reason = reason
        db.session.commit()
    
    def extend_expiration(self, days=30):
        """Extend API key expiration"""
        if self.expires_at:
            self.expires_at = self.expires_at + timedelta(days=days)
        else:
            self.expires_at = datetime.utcnow() + timedelta(days=days)
        db.session.commit()
    
    def to_dict(self, include_key=False):
        """Convert API key to dictionary"""
        data = super().to_dict()
        data['permissions'] = self.get_permissions()
        data['scopes'] = self.get_scopes()
        data['is_valid'] = self.is_valid()
        
        # Only include key hash if explicitly requested (for verification)
        if not include_key:
            data.pop('key_hash', None)
        
        return data
    
    def __repr__(self):
        return f'<APIKey {self.name} for user {self.user_id}>'

