from src.models.database import db, BaseModel
from datetime import datetime, timedelta
import json

class Subscription(BaseModel):
    __tablename__ = 'subscriptions'
    
    # User Information
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Stripe Information
    stripe_subscription_id = db.Column(db.String(100), unique=True)
    stripe_customer_id = db.Column(db.String(100))
    stripe_price_id = db.Column(db.String(100))
    
    # Subscription Details
    tier = db.Column(db.String(20), nullable=False)  # free, pro, enterprise
    status = db.Column(db.String(20), default='active')  # active, canceled, past_due, unpaid
    
    # Billing Information
    billing_cycle = db.Column(db.String(20), default='monthly')  # monthly, yearly
    amount = db.Column(db.Integer, default=0)  # amount in cents
    currency = db.Column(db.String(3), default='USD')
    
    # Dates
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime)
    trial_end_date = db.Column(db.DateTime)
    current_period_start = db.Column(db.DateTime)
    current_period_end = db.Column(db.DateTime)
    
    # Cancellation
    cancel_at_period_end = db.Column(db.Boolean, default=False)
    canceled_at = db.Column(db.DateTime)
    cancellation_reason = db.Column(db.String(255))
    
    # Usage Tracking
    usage_data = db.Column(db.Text)  # JSON data for usage tracking
    
    # Relationships
    user = db.relationship('User', backref='subscription_history')
    payments = db.relationship('Payment', backref='subscription', lazy='dynamic')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.usage_data:
            self.usage_data = json.dumps({
                'api_calls_used': 0,
                'storage_used': 0,
                'bots_created': 0,
                'workflows_created': 0
            })
    
    def get_usage_data(self):
        """Get usage data as dict"""
        try:
            return json.loads(self.usage_data) if self.usage_data else {}
        except:
            return {}
    
    def set_usage_data(self, data_dict):
        """Set usage data from dict"""
        self.usage_data = json.dumps(data_dict)
    
    def update_usage(self, metric, value):
        """Update specific usage metric"""
        usage = self.get_usage_data()
        usage[metric] = usage.get(metric, 0) + value
        self.set_usage_data(usage)
        db.session.commit()
    
    def is_active(self):
        """Check if subscription is currently active"""
        return (
            self.status == 'active' and
            (not self.end_date or self.end_date > datetime.utcnow())
        )
    
    def is_trial(self):
        """Check if subscription is in trial period"""
        return (
            self.trial_end_date and
            self.trial_end_date > datetime.utcnow()
        )
    
    def days_until_renewal(self):
        """Get days until next renewal"""
        if not self.current_period_end:
            return None
        delta = self.current_period_end - datetime.utcnow()
        return max(0, delta.days)
    
    def get_tier_limits(self):
        """Get limits for current tier"""
        limits = {
            'free': {
                'max_bots': 3,
                'max_workflows': 5,
                'max_api_calls_per_month': 1000,
                'max_storage_mb': 100,
                'marketplace_publishing': False,
                'priority_support': False,
                'advanced_analytics': False,
                'price_monthly': 0,
                'price_yearly': 0
            },
            'pro': {
                'max_bots': 25,
                'max_workflows': 50,
                'max_api_calls_per_month': 10000,
                'max_storage_mb': 1000,
                'marketplace_publishing': True,
                'priority_support': True,
                'advanced_analytics': True,
                'price_monthly': 2900,  # $29.00
                'price_yearly': 29000   # $290.00 (2 months free)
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
                'dedicated_support': True,
                'white_label': True,
                'price_monthly': 9900,  # $99.00
                'price_yearly': 99000   # $990.00 (2 months free)
            }
        }
        return limits.get(self.tier, limits['free'])
    
    def can_upgrade_to(self, new_tier):
        """Check if can upgrade to new tier"""
        tier_hierarchy = ['free', 'pro', 'enterprise']
        current_index = tier_hierarchy.index(self.tier) if self.tier in tier_hierarchy else 0
        new_index = tier_hierarchy.index(new_tier) if new_tier in tier_hierarchy else 0
        return new_index > current_index
    
    def calculate_prorated_amount(self, new_tier):
        """Calculate prorated amount for tier change"""
        if not self.current_period_end:
            return 0
        
        days_remaining = (self.current_period_end - datetime.utcnow()).days
        if days_remaining <= 0:
            return 0
        
        new_limits = {
            'pro': {'monthly': 2900, 'yearly': 29000},
            'enterprise': {'monthly': 9900, 'yearly': 99000}
        }.get(new_tier, {'monthly': 0, 'yearly': 0})
        
        current_limits = self.get_tier_limits()
        
        # Calculate daily rate difference
        cycle_days = 30 if self.billing_cycle == 'monthly' else 365
        new_daily_rate = new_limits[self.billing_cycle] / cycle_days
        current_daily_rate = current_limits[f'price_{self.billing_cycle}'] / cycle_days
        
        return int((new_daily_rate - current_daily_rate) * days_remaining)
    
    def to_dict(self):
        """Convert subscription to dictionary"""
        data = super().to_dict()
        data['usage_data'] = self.get_usage_data()
        data['tier_limits'] = self.get_tier_limits()
        data['is_active'] = self.is_active()
        data['is_trial'] = self.is_trial()
        data['days_until_renewal'] = self.days_until_renewal()
        return data
    
    def __repr__(self):
        return f'<Subscription {self.tier} for user {self.user_id}>'


class Payment(BaseModel):
    __tablename__ = 'payments'
    
    # Subscription Information
    subscription_id = db.Column(db.String(36), db.ForeignKey('subscriptions.id'))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Stripe Information
    stripe_payment_intent_id = db.Column(db.String(100), unique=True)
    stripe_invoice_id = db.Column(db.String(100))
    stripe_charge_id = db.Column(db.String(100))
    
    # Payment Details
    amount = db.Column(db.Integer, nullable=False)  # amount in cents
    currency = db.Column(db.String(3), default='USD')
    status = db.Column(db.String(20), nullable=False)  # succeeded, failed, pending, refunded
    
    # Payment Method
    payment_method_type = db.Column(db.String(50))  # card, bank_transfer, etc.
    payment_method_details = db.Column(db.Text)  # JSON details about payment method
    
    # Transaction Information
    description = db.Column(db.String(255))
    invoice_url = db.Column(db.String(255))
    receipt_url = db.Column(db.String(255))
    
    # Dates
    paid_at = db.Column(db.DateTime)
    failed_at = db.Column(db.DateTime)
    refunded_at = db.Column(db.DateTime)
    
    # Failure Information
    failure_code = db.Column(db.String(50))
    failure_message = db.Column(db.String(255))
    
    # Refund Information
    refund_amount = db.Column(db.Integer, default=0)
    refund_reason = db.Column(db.String(255))
    
    # Relationships
    user = db.relationship('User', backref='payments')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.payment_method_details:
            self.payment_method_details = json.dumps({})
    
    def get_payment_method_details(self):
        """Get payment method details as dict"""
        try:
            return json.loads(self.payment_method_details) if self.payment_method_details else {}
        except:
            return {}
    
    def set_payment_method_details(self, details_dict):
        """Set payment method details from dict"""
        self.payment_method_details = json.dumps(details_dict)
    
    def is_successful(self):
        """Check if payment was successful"""
        return self.status == 'succeeded'
    
    def is_refunded(self):
        """Check if payment was refunded"""
        return self.refund_amount > 0
    
    def get_net_amount(self):
        """Get net amount after refunds"""
        return self.amount - self.refund_amount
    
    def format_amount(self):
        """Format amount as currency string"""
        return f"${self.amount / 100:.2f}"
    
    def format_refund_amount(self):
        """Format refund amount as currency string"""
        return f"${self.refund_amount / 100:.2f}"
    
    def to_dict(self):
        """Convert payment to dictionary"""
        data = super().to_dict()
        data['payment_method_details'] = self.get_payment_method_details()
        data['is_successful'] = self.is_successful()
        data['is_refunded'] = self.is_refunded()
        data['net_amount'] = self.get_net_amount()
        data['formatted_amount'] = self.format_amount()
        data['formatted_refund_amount'] = self.format_refund_amount()
        return data
    
    def __repr__(self):
        return f'<Payment {self.format_amount()} - {self.status}>'

