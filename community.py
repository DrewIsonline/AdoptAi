from src.models.database import db, BaseModel
from datetime import datetime
import json

class CommunityPost(BaseModel):
    __tablename__ = 'community_posts'
    
    # Post Information
    author_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    post_type = db.Column(db.String(50), default='discussion')  # discussion, question, showcase, tutorial
    
    # Categorization
    category = db.Column(db.String(50))  # general, bots, workflows, help, announcements
    tags = db.Column(db.Text)  # JSON array of tags
    
    # Status
    is_published = db.Column(db.Boolean, default=True)
    is_pinned = db.Column(db.Boolean, default=False)
    is_locked = db.Column(db.Boolean, default=False)
    is_featured = db.Column(db.Boolean, default=False)
    
    # Engagement
    view_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    reply_count = db.Column(db.Integer, default=0)
    
    # Moderation
    is_approved = db.Column(db.Boolean, default=True)
    is_flagged = db.Column(db.Boolean, default=False)
    flag_count = db.Column(db.Integer, default=0)
    moderation_notes = db.Column(db.Text)
    
    # Media
    attachments = db.Column(db.Text)  # JSON array of attachment URLs
    
    # Relationships
    author = db.relationship('User', backref='community_posts')
    replies = db.relationship('CommunityReply', backref='post', lazy='dynamic', cascade='all, delete-orphan')
    likes = db.relationship('CommunityLike', backref='post', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.tags:
            self.tags = json.dumps([])
        if not self.attachments:
            self.attachments = json.dumps([])
    
    def get_tags(self):
        """Get tags as list"""
        try:
            return json.loads(self.tags) if self.tags else []
        except:
            return []
    
    def set_tags(self, tags_list):
        """Set tags from list"""
        self.tags = json.dumps(tags_list)
    
    def get_attachments(self):
        """Get attachments as list"""
        try:
            return json.loads(self.attachments) if self.attachments else []
        except:
            return []
    
    def set_attachments(self, attachments_list):
        """Set attachments from list"""
        self.attachments = json.dumps(attachments_list)
    
    def increment_view(self):
        """Increment view count"""
        self.view_count += 1
        db.session.commit()
    
    def add_like(self, user_id):
        """Add like from user"""
        existing_like = CommunityLike.query.filter_by(
            post_id=self.id, 
            user_id=user_id
        ).first()
        
        if not existing_like:
            like = CommunityLike(post_id=self.id, user_id=user_id)
            db.session.add(like)
            self.like_count += 1
            db.session.commit()
            return True
        return False
    
    def remove_like(self, user_id):
        """Remove like from user"""
        like = CommunityLike.query.filter_by(
            post_id=self.id, 
            user_id=user_id
        ).first()
        
        if like:
            db.session.delete(like)
            self.like_count = max(0, self.like_count - 1)
            db.session.commit()
            return True
        return False
    
    def is_liked_by(self, user_id):
        """Check if user has liked this post"""
        return CommunityLike.query.filter_by(
            post_id=self.id, 
            user_id=user_id
        ).first() is not None
    
    def can_be_edited_by(self, user):
        """Check if user can edit this post"""
        return (
            user.id == self.author_id or 
            user.user_type in ['admin', 'moderator']
        )
    
    def can_be_deleted_by(self, user):
        """Check if user can delete this post"""
        return (
            user.id == self.author_id or 
            user.user_type in ['admin', 'moderator']
        )
    
    def get_recent_replies(self, limit=5):
        """Get recent replies"""
        return self.replies.order_by(CommunityReply.created_at.desc()).limit(limit).all()
    
    def to_dict(self, include_replies=False, current_user_id=None):
        """Convert post to dictionary"""
        data = super().to_dict()
        
        # Add parsed JSON fields
        data['tags'] = self.get_tags()
        data['attachments'] = self.get_attachments()
        
        # Add author information
        if hasattr(self, 'author') and self.author:
            data['author'] = {
                'id': self.author.id,
                'username': self.author.username,
                'display_name': self.author.display_name,
                'is_verified': self.author.is_verified,
                'avatar_url': self.author.avatar_url
            }
        
        # Add user-specific information
        if current_user_id:
            data['is_liked'] = self.is_liked_by(current_user_id)
            data['can_edit'] = self.can_be_edited_by(type('User', (), {'id': current_user_id})())
            data['can_delete'] = self.can_be_deleted_by(type('User', (), {'id': current_user_id})())
        
        # Include replies if requested
        if include_replies:
            data['recent_replies'] = [reply.to_dict() for reply in self.get_recent_replies()]
        
        return data
    
    def __repr__(self):
        return f'<CommunityPost {self.title}>'


class CommunityReply(BaseModel):
    __tablename__ = 'community_replies'
    
    # Reply Information
    post_id = db.Column(db.String(36), db.ForeignKey('community_posts.id'), nullable=False)
    author_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    
    # Threading
    parent_reply_id = db.Column(db.String(36), db.ForeignKey('community_replies.id'))
    
    # Status
    is_approved = db.Column(db.Boolean, default=True)
    is_flagged = db.Column(db.Boolean, default=False)
    is_solution = db.Column(db.Boolean, default=False)  # marked as solution for questions
    
    # Engagement
    like_count = db.Column(db.Integer, default=0)
    
    # Relationships
    author = db.relationship('User', backref='community_replies')
    parent_reply = db.relationship('CommunityReply', remote_side='CommunityReply.id', backref='child_replies')
    likes = db.relationship('CommunityReplyLike', backref='reply', lazy='dynamic', cascade='all, delete-orphan')
    
    def add_like(self, user_id):
        """Add like from user"""
        existing_like = CommunityReplyLike.query.filter_by(
            reply_id=self.id, 
            user_id=user_id
        ).first()
        
        if not existing_like:
            like = CommunityReplyLike(reply_id=self.id, user_id=user_id)
            db.session.add(like)
            self.like_count += 1
            db.session.commit()
            return True
        return False
    
    def remove_like(self, user_id):
        """Remove like from user"""
        like = CommunityReplyLike.query.filter_by(
            reply_id=self.id, 
            user_id=user_id
        ).first()
        
        if like:
            db.session.delete(like)
            self.like_count = max(0, self.like_count - 1)
            db.session.commit()
            return True
        return False
    
    def is_liked_by(self, user_id):
        """Check if user has liked this reply"""
        return CommunityReplyLike.query.filter_by(
            reply_id=self.id, 
            user_id=user_id
        ).first() is not None
    
    def can_be_edited_by(self, user):
        """Check if user can edit this reply"""
        return (
            user.id == self.author_id or 
            user.user_type in ['admin', 'moderator']
        )
    
    def can_be_deleted_by(self, user):
        """Check if user can delete this reply"""
        return (
            user.id == self.author_id or 
            user.user_type in ['admin', 'moderator']
        )
    
    def to_dict(self, current_user_id=None):
        """Convert reply to dictionary"""
        data = super().to_dict()
        
        # Add author information
        if hasattr(self, 'author') and self.author:
            data['author'] = {
                'id': self.author.id,
                'username': self.author.username,
                'display_name': self.author.display_name,
                'is_verified': self.author.is_verified,
                'avatar_url': self.author.avatar_url
            }
        
        # Add user-specific information
        if current_user_id:
            data['is_liked'] = self.is_liked_by(current_user_id)
            data['can_edit'] = self.can_be_edited_by(type('User', (), {'id': current_user_id})())
            data['can_delete'] = self.can_be_deleted_by(type('User', (), {'id': current_user_id})())
        
        return data
    
    def __repr__(self):
        return f'<CommunityReply {self.id}>'


class CommunityLike(BaseModel):
    __tablename__ = 'community_likes'
    
    # Like Information
    post_id = db.Column(db.String(36), db.ForeignKey('community_posts.id'), nullable=False)
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Relationships
    user = db.relationship('User', backref='community_likes')
    
    def __repr__(self):
        return f'<CommunityLike post:{self.post_id} user:{self.user_id}>'


class CommunityReplyLike(BaseModel):
    __tablename__ = 'community_reply_likes'
    
    # Like Information
    reply_id = db.Column(db.String(36), db.ForeignKey('community_replies.id'), nullable=False)
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Relationships
    user = db.relationship('User', backref='community_reply_likes')
    
    def __repr__(self):
        return f'<CommunityReplyLike reply:{self.reply_id} user:{self.user_id}>'


class CommunityCategory(BaseModel):
    __tablename__ = 'community_categories'
    
    # Category Information
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    
    # Display
    icon = db.Column(db.String(50))  # icon name or URL
    color = db.Column(db.String(7))  # hex color code
    sort_order = db.Column(db.Integer, default=0)
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    is_default = db.Column(db.Boolean, default=False)
    
    # Statistics
    post_count = db.Column(db.Integer, default=0)
    
    # Permissions
    can_post = db.Column(db.Text)  # JSON array of user types who can post
    can_moderate = db.Column(db.Text)  # JSON array of user types who can moderate
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.can_post:
            self.can_post = json.dumps(['user', 'creator', 'admin'])
        if not self.can_moderate:
            self.can_moderate = json.dumps(['admin', 'moderator'])
    
    def get_can_post(self):
        """Get can_post as list"""
        try:
            return json.loads(self.can_post) if self.can_post else []
        except:
            return []
    
    def set_can_post(self, user_types_list):
        """Set can_post from list"""
        self.can_post = json.dumps(user_types_list)
    
    def get_can_moderate(self):
        """Get can_moderate as list"""
        try:
            return json.loads(self.can_moderate) if self.can_moderate else []
        except:
            return []
    
    def set_can_moderate(self, user_types_list):
        """Set can_moderate from list"""
        self.can_moderate = json.dumps(user_types_list)
    
    def can_user_post(self, user):
        """Check if user can post in this category"""
        allowed_types = self.get_can_post()
        return user.user_type in allowed_types
    
    def can_user_moderate(self, user):
        """Check if user can moderate this category"""
        allowed_types = self.get_can_moderate()
        return user.user_type in allowed_types
    
    def increment_post_count(self):
        """Increment post count"""
        self.post_count += 1
        db.session.commit()
    
    def decrement_post_count(self):
        """Decrement post count"""
        self.post_count = max(0, self.post_count - 1)
        db.session.commit()
    
    def to_dict(self):
        """Convert category to dictionary"""
        data = super().to_dict()
        data['can_post'] = self.get_can_post()
        data['can_moderate'] = self.get_can_moderate()
        return data
    
    def __repr__(self):
        return f'<CommunityCategory {self.name}>'

