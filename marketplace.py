from src.models.database import db, BaseModel
from datetime import datetime
import json

class MarketplaceListing(BaseModel):
    __tablename__ = 'marketplace_listings'
    
    # Bot Information
    bot_id = db.Column(db.String(36), db.ForeignKey('bots.id'), nullable=False)
    creator_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Listing Information
    title = db.Column(db.String(200), nullable=False)
    short_description = db.Column(db.String(500))
    long_description = db.Column(db.Text)
    category = db.Column(db.String(50), nullable=False)
    tags = db.Column(db.Text)  # JSON array of tags
    
    # Pricing
    is_free = db.Column(db.Boolean, default=True)
    price = db.Column(db.Integer, default=0)  # price in cents
    currency = db.Column(db.String(3), default='USD')
    license_type = db.Column(db.String(50), default='standard')  # standard, commercial, enterprise
    
    # Status
    is_published = db.Column(db.Boolean, default=False)
    is_featured = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=False)
    approval_status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    
    # Statistics
    view_count = db.Column(db.Integer, default=0)
    download_count = db.Column(db.Integer, default=0)
    rating_average = db.Column(db.Float, default=0.0)
    rating_count = db.Column(db.Integer, default=0)
    
    # Media
    thumbnail_url = db.Column(db.String(255))
    screenshots = db.Column(db.Text)  # JSON array of screenshot URLs
    demo_video_url = db.Column(db.String(255))
    
    # Metadata
    version = db.Column(db.String(20), default='1.0.0')
    compatibility = db.Column(db.Text)  # JSON array of compatible platforms/versions
    requirements = db.Column(db.Text)  # JSON object with system requirements
    
    # Moderation
    moderation_notes = db.Column(db.Text)
    rejected_reason = db.Column(db.String(255))
    
    # Relationships
    creator = db.relationship('User', backref='marketplace_listings')
    reviews = db.relationship('MarketplaceReview', backref='listing', lazy='dynamic', cascade='all, delete-orphan')
    downloads = db.relationship('MarketplaceDownload', backref='listing', lazy='dynamic')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.tags:
            self.tags = json.dumps([])
        if not self.screenshots:
            self.screenshots = json.dumps([])
        if not self.compatibility:
            self.compatibility = json.dumps(['web', 'api'])
        if not self.requirements:
            self.requirements = json.dumps({
                'min_memory': '512MB',
                'min_storage': '10MB',
                'api_access': True
            })
    
    def get_tags(self):
        """Get tags as list"""
        try:
            return json.loads(self.tags) if self.tags else []
        except:
            return []
    
    def set_tags(self, tags_list):
        """Set tags from list"""
        self.tags = json.dumps(tags_list)
    
    def get_screenshots(self):
        """Get screenshots as list"""
        try:
            return json.loads(self.screenshots) if self.screenshots else []
        except:
            return []
    
    def set_screenshots(self, screenshots_list):
        """Set screenshots from list"""
        self.screenshots = json.dumps(screenshots_list)
    
    def get_compatibility(self):
        """Get compatibility as list"""
        try:
            return json.loads(self.compatibility) if self.compatibility else []
        except:
            return []
    
    def set_compatibility(self, compatibility_list):
        """Set compatibility from list"""
        self.compatibility = json.dumps(compatibility_list)
    
    def get_requirements(self):
        """Get requirements as dict"""
        try:
            return json.loads(self.requirements) if self.requirements else {}
        except:
            return {}
    
    def set_requirements(self, requirements_dict):
        """Set requirements from dict"""
        self.requirements = json.dumps(requirements_dict)
    
    def increment_view(self):
        """Increment view count"""
        self.view_count += 1
        db.session.commit()
    
    def increment_download(self):
        """Increment download count"""
        self.download_count += 1
        db.session.commit()
    
    def update_rating(self, new_rating):
        """Update average rating with new rating"""
        if self.rating_count == 0:
            self.rating_average = new_rating
        else:
            total_rating = self.rating_average * self.rating_count
            total_rating += new_rating
            self.rating_count += 1
            self.rating_average = total_rating / self.rating_count
        
        self.rating_count += 1
        db.session.commit()
    
    def can_be_downloaded_by(self, user):
        """Check if user can download this listing"""
        if self.is_free:
            return True
        
        # Check if user has appropriate subscription for paid content
        if user.subscription_tier in ['pro', 'enterprise']:
            return True
        
        return False
    
    def format_price(self):
        """Format price as currency string"""
        if self.is_free:
            return "Free"
        return f"${self.price / 100:.2f}"
    
    def get_recent_reviews(self, limit=5):
        """Get recent reviews"""
        return self.reviews.order_by(MarketplaceReview.created_at.desc()).limit(limit).all()
    
    def to_dict(self, include_reviews=False):
        """Convert listing to dictionary"""
        data = super().to_dict()
        
        # Add parsed JSON fields
        data['tags'] = self.get_tags()
        data['screenshots'] = self.get_screenshots()
        data['compatibility'] = self.get_compatibility()
        data['requirements'] = self.get_requirements()
        data['formatted_price'] = self.format_price()
        
        # Add creator information
        if hasattr(self, 'creator') and self.creator:
            data['creator'] = {
                'id': self.creator.id,
                'username': self.creator.username,
                'display_name': self.creator.display_name,
                'is_verified': self.creator.is_verified
            }
        
        # Add bot information
        if hasattr(self, 'bot') and self.bot:
            data['bot'] = {
                'id': self.bot.id,
                'name': self.bot.name,
                'category': self.bot.category,
                'version': self.bot.version
            }
        
        # Include reviews if requested
        if include_reviews:
            data['recent_reviews'] = [review.to_dict() for review in self.get_recent_reviews()]
        
        return data
    
    def __repr__(self):
        return f'<MarketplaceListing {self.title}>'


class MarketplaceReview(BaseModel):
    __tablename__ = 'marketplace_reviews'
    
    # Review Information
    listing_id = db.Column(db.String(36), db.ForeignKey('marketplace_listings.id'), nullable=False)
    reviewer_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Review Content
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    
    # Review Status
    is_verified_purchase = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=True)
    is_helpful_count = db.Column(db.Integer, default=0)
    
    # Moderation
    is_flagged = db.Column(db.Boolean, default=False)
    flag_reason = db.Column(db.String(255))
    
    # Relationships
    reviewer = db.relationship('User', backref='marketplace_reviews')
    
    def can_be_edited_by(self, user):
        """Check if user can edit this review"""
        return user.id == self.reviewer_id
    
    def can_be_deleted_by(self, user):
        """Check if user can delete this review"""
        return (
            user.id == self.reviewer_id or 
            user.user_type in ['admin', 'moderator']
        )
    
    def to_dict(self):
        """Convert review to dictionary"""
        data = super().to_dict()
        
        # Add reviewer information
        if hasattr(self, 'reviewer') and self.reviewer:
            data['reviewer'] = {
                'id': self.reviewer.id,
                'username': self.reviewer.username,
                'display_name': self.reviewer.display_name,
                'is_verified': self.reviewer.is_verified
            }
        
        return data
    
    def __repr__(self):
        return f'<MarketplaceReview {self.rating} stars>'


class MarketplaceDownload(BaseModel):
    __tablename__ = 'marketplace_downloads'
    
    # Download Information
    listing_id = db.Column(db.String(36), db.ForeignKey('marketplace_listings.id'), nullable=False)
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Download Details
    download_type = db.Column(db.String(20), default='free')  # free, purchased, trial
    payment_id = db.Column(db.String(36), db.ForeignKey('payments.id'))
    
    # Status
    is_successful = db.Column(db.Boolean, default=True)
    download_url = db.Column(db.String(255))
    expires_at = db.Column(db.DateTime)
    
    # Usage Tracking
    install_count = db.Column(db.Integer, default=0)
    last_used = db.Column(db.DateTime)
    
    # Relationships
    user = db.relationship('User', backref='marketplace_downloads')
    payment = db.relationship('Payment', backref='downloads')
    
    def is_expired(self):
        """Check if download link is expired"""
        return self.expires_at and self.expires_at < datetime.utcnow()
    
    def can_be_downloaded(self):
        """Check if can still be downloaded"""
        return self.is_successful and not self.is_expired()
    
    def record_install(self):
        """Record bot installation"""
        self.install_count += 1
        self.last_used = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        """Convert download to dictionary"""
        data = super().to_dict()
        data['is_expired'] = self.is_expired()
        data['can_be_downloaded'] = self.can_be_downloaded()
        return data
    
    def __repr__(self):
        return f'<MarketplaceDownload {self.listing_id} by {self.user_id}>'

