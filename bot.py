from src.models.database import db, BaseModel
from datetime import datetime
import json

class Bot(BaseModel):
    __tablename__ = 'bots'
    
    # Basic Information
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50), nullable=False)  # customer_service, creative, technical, etc.
    tags = db.Column(db.Text)  # JSON array of tags
    
    # Owner Information
    owner_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # AI Configuration
    ai_provider = db.Column(db.String(50), default='openai')  # openai, anthropic, google
    ai_model = db.Column(db.String(100), default='gpt-4')
    system_prompt = db.Column(db.Text)
    temperature = db.Column(db.Float, default=0.7)
    max_tokens = db.Column(db.Integer, default=1000)
    
    # Bot Behavior
    personality = db.Column(db.Text)  # JSON object describing personality traits
    capabilities = db.Column(db.Text)  # JSON array of capabilities
    limitations = db.Column(db.Text)  # JSON array of limitations
    
    # Status and Visibility
    is_active = db.Column(db.Boolean, default=True)
    is_public = db.Column(db.Boolean, default=False)
    is_published_to_marketplace = db.Column(db.Boolean, default=False)
    
    # Usage Statistics
    usage_count = db.Column(db.Integer, default=0)
    total_conversations = db.Column(db.Integer, default=0)
    total_tokens_used = db.Column(db.BigInteger, default=0)
    average_rating = db.Column(db.Float, default=0.0)
    rating_count = db.Column(db.Integer, default=0)
    
    # File Attachments
    avatar_url = db.Column(db.String(255))
    training_data_url = db.Column(db.String(255))
    config_file_url = db.Column(db.String(255))
    
    # Versioning
    version = db.Column(db.String(20), default='1.0.0')
    changelog = db.Column(db.Text)  # JSON array of version changes
    
    # Relationships
    owner = db.relationship('User', backref='bots')
    marketplace_listing = db.relationship('MarketplaceListing', backref='bot', uselist=False)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.tags:
            self.tags = json.dumps([])
        if not self.personality:
            self.personality = json.dumps({
                'tone': 'professional',
                'style': 'helpful',
                'formality': 'moderate'
            })
        if not self.capabilities:
            self.capabilities = json.dumps([
                'text_generation',
                'question_answering',
                'conversation'
            ])
        if not self.limitations:
            self.limitations = json.dumps([
                'no_real_time_data',
                'no_file_execution',
                'no_external_api_calls'
            ])
        if not self.changelog:
            self.changelog = json.dumps([{
                'version': '1.0.0',
                'date': datetime.utcnow().isoformat(),
                'changes': ['Initial bot creation']
            }])
    
    def get_tags(self):
        """Get tags as list"""
        try:
            return json.loads(self.tags) if self.tags else []
        except:
            return []
    
    def set_tags(self, tags_list):
        """Set tags from list"""
        self.tags = json.dumps(tags_list)
    
    def get_personality(self):
        """Get personality as dict"""
        try:
            return json.loads(self.personality) if self.personality else {}
        except:
            return {}
    
    def set_personality(self, personality_dict):
        """Set personality from dict"""
        self.personality = json.dumps(personality_dict)
    
    def get_capabilities(self):
        """Get capabilities as list"""
        try:
            return json.loads(self.capabilities) if self.capabilities else []
        except:
            return []
    
    def set_capabilities(self, capabilities_list):
        """Set capabilities from list"""
        self.capabilities = json.dumps(capabilities_list)
    
    def get_limitations(self):
        """Get limitations as list"""
        try:
            return json.loads(self.limitations) if self.limitations else []
        except:
            return []
    
    def set_limitations(self, limitations_list):
        """Set limitations from list"""
        self.limitations = json.dumps(limitations_list)
    
    def get_changelog(self):
        """Get changelog as list"""
        try:
            return json.loads(self.changelog) if self.changelog else []
        except:
            return []
    
    def add_changelog_entry(self, version, changes):
        """Add new changelog entry"""
        changelog = self.get_changelog()
        changelog.append({
            'version': version,
            'date': datetime.utcnow().isoformat(),
            'changes': changes
        })
        self.changelog = json.dumps(changelog)
        self.version = version
    
    def increment_usage(self, tokens_used=0):
        """Increment usage statistics"""
        self.usage_count += 1
        self.total_conversations += 1
        self.total_tokens_used += tokens_used
        db.session.commit()
    
    def update_rating(self, new_rating):
        """Update average rating with new rating"""
        if self.rating_count == 0:
            self.average_rating = new_rating
        else:
            total_rating = self.average_rating * self.rating_count
            total_rating += new_rating
            self.rating_count += 1
            self.average_rating = total_rating / self.rating_count
        
        self.rating_count += 1
        db.session.commit()
    
    def get_ai_config(self):
        """Get AI configuration for API calls"""
        return {
            'provider': self.ai_provider,
            'model': self.ai_model,
            'system_prompt': self.system_prompt,
            'temperature': self.temperature,
            'max_tokens': self.max_tokens
        }
    
    def can_be_published(self):
        """Check if bot can be published to marketplace"""
        return (
            self.name and 
            self.description and 
            self.category and 
            self.system_prompt and
            self.owner.can_publish_to_marketplace()
        )
    
    def to_dict(self, include_config=False):
        """Convert bot to dictionary"""
        data = super().to_dict()
        
        # Add parsed JSON fields
        data['tags'] = self.get_tags()
        data['personality'] = self.get_personality()
        data['capabilities'] = self.get_capabilities()
        data['limitations'] = self.get_limitations()
        data['changelog'] = self.get_changelog()
        
        # Add owner information
        if hasattr(self, 'owner') and self.owner:
            data['owner'] = {
                'id': self.owner.id,
                'username': self.owner.username,
                'display_name': self.owner.display_name,
                'is_verified': self.owner.is_verified
            }
        
        # Include AI configuration only if requested
        if include_config:
            data['ai_config'] = self.get_ai_config()
        
        return data
    
    def __repr__(self):
        return f'<Bot {self.name}>'

