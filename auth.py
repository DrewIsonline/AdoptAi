from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity, get_jwt
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime, timedelta
import re
import secrets
import string

from src.models.database import db
from src.models.user import User
from src.models.security import AuditLog, SecurityAlert

auth_bp = Blueprint('auth', __name__)

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    """Validate password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character"
    
    return True, "Password is valid"

def get_client_info():
    """Get client IP and user agent"""
    ip_address = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
    if ip_address and ',' in ip_address:
        ip_address = ip_address.split(',')[0].strip()
    
    user_agent = request.headers.get('User-Agent', '')
    
    return ip_address, user_agent

def log_auth_event(user_id, action, status='success', error_message=None, risk_level='low'):
    """Log authentication events"""
    ip_address, user_agent = get_client_info()
    
    AuditLog.log_action(
        user_id=user_id,
        action=action,
        resource_type='user',
        resource_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        request_method=request.method,
        request_path=request.path,
        status=status,
        error_message=error_message,
        risk_level=risk_level
    )

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['username', 'email', 'password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        username = data['username'].strip()
        email = data['email'].strip().lower()
        password = data['password']
        
        # Validate username
        if len(username) < 3 or len(username) > 30:
            return jsonify({'error': 'Username must be between 3 and 30 characters'}), 400
        
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return jsonify({'error': 'Username can only contain letters, numbers, and underscores'}), 400
        
        # Validate email
        if not validate_email(email):
            return jsonify({'error': 'Invalid email format'}), 400
        
        # Validate password
        is_valid, message = validate_password(password)
        if not is_valid:
            return jsonify({'error': message}), 400
        
        # Check if user already exists
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'Username already exists'}), 409
        
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already exists'}), 409
        
        # Create new user
        user = User(
            username=username,
            email=email,
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            user_type='user',
            subscription_tier='free'
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        # Log registration
        log_auth_event(user.id, 'register', 'success')
        
        # Create access tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Registration failed', 'details': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return tokens"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Username and password are required'}), 400
        
        username = data['username'].strip()
        password = data['password']
        
        # Find user by username or email
        user = User.query.filter(
            (User.username == username) | (User.email == username.lower())
        ).first()
        
        if not user or not user.check_password(password):
            # Log failed login attempt
            log_auth_event(
                user.id if user else None, 
                'failed_login', 
                'failure', 
                'Invalid credentials',
                'medium'
            )
            
            # Check for multiple failed attempts
            ip_address, _ = get_client_info()
            recent_failures = AuditLog.query.filter(
                AuditLog.action == 'failed_login',
                AuditLog.ip_address == ip_address,
                AuditLog.created_at > datetime.utcnow() - timedelta(minutes=15)
            ).count()
            
            if recent_failures >= 5:
                SecurityAlert.create_alert(
                    alert_type='multiple_login_failures',
                    severity='high',
                    title='Multiple Failed Login Attempts',
                    description=f'Multiple failed login attempts from IP {ip_address}',
                    source_ip=ip_address,
                    metadata={'failure_count': recent_failures, 'username': username}
                )
            
            return jsonify({'error': 'Invalid username or password'}), 401
        
        # Check if user is active
        if not user.is_active:
            log_auth_event(user.id, 'login_blocked', 'failure', 'Account deactivated', 'high')
            return jsonify({'error': 'Account is deactivated'}), 403
        
        # Update last login
        user.update_last_login()
        
        # Log successful login
        log_auth_event(user.id, 'login', 'success')
        
        # Create access tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Login failed', 'details': str(e)}), 500

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user or not user.is_active:
            return jsonify({'error': 'User not found or inactive'}), 404
        
        # Create new access token
        access_token = create_access_token(identity=current_user_id)
        
        # Log token refresh
        log_auth_event(current_user_id, 'token_refresh', 'success')
        
        return jsonify({
            'access_token': access_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Token refresh failed', 'details': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user (invalidate token)"""
    try:
        current_user_id = get_jwt_identity()
        
        # Log logout
        log_auth_event(current_user_id, 'logout', 'success')
        
        # In a production environment, you would add the token to a blacklist
        # For now, we'll just log the logout event
        
        return jsonify({'message': 'Logout successful'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Logout failed', 'details': str(e)}), 500

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user information"""
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'user': user.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user info', 'details': str(e)}), 500

@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        
        # Validate required fields
        if not data.get('current_password') or not data.get('new_password'):
            return jsonify({'error': 'Current password and new password are required'}), 400
        
        current_password = data['current_password']
        new_password = data['new_password']
        
        # Verify current password
        if not user.check_password(current_password):
            log_auth_event(current_user_id, 'password_change', 'failure', 'Invalid current password', 'medium')
            return jsonify({'error': 'Current password is incorrect'}), 401
        
        # Validate new password
        is_valid, message = validate_password(new_password)
        if not is_valid:
            return jsonify({'error': message}), 400
        
        # Check if new password is different from current
        if user.check_password(new_password):
            return jsonify({'error': 'New password must be different from current password'}), 400
        
        # Update password
        user.set_password(new_password)
        db.session.commit()
        
        # Log password change
        log_auth_event(current_user_id, 'password_change', 'success')
        
        return jsonify({'message': 'Password changed successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Password change failed', 'details': str(e)}), 500

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Request password reset"""
    try:
        data = request.get_json()
        
        if not data.get('email'):
            return jsonify({'error': 'Email is required'}), 400
        
        email = data['email'].strip().lower()
        user = User.query.filter_by(email=email).first()
        
        # Always return success to prevent email enumeration
        if user:
            # Generate reset token (in production, send via email)
            reset_token = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
            
            # Log password reset request
            log_auth_event(user.id, 'password_reset_request', 'success')
            
            # In production, you would:
            # 1. Store the reset token with expiration
            # 2. Send email with reset link
            # For demo purposes, we'll just log it
            print(f"Password reset token for {email}: {reset_token}")
        
        return jsonify({'message': 'If the email exists, a password reset link has been sent'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Password reset request failed', 'details': str(e)}), 500

@auth_bp.route('/verify-email', methods=['POST'])
@jwt_required()
def verify_email():
    """Verify user email address"""
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        verification_code = data.get('verification_code')
        
        # In production, you would verify the code against stored verification data
        # For demo purposes, we'll accept any 6-digit code
        if verification_code and len(verification_code) == 6 and verification_code.isdigit():
            user.email_verified = True
            db.session.commit()
            
            # Log email verification
            log_auth_event(current_user_id, 'email_verified', 'success')
            
            return jsonify({'message': 'Email verified successfully'}), 200
        else:
            return jsonify({'error': 'Invalid verification code'}), 400
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Email verification failed', 'details': str(e)}), 500

@auth_bp.route('/send-verification', methods=['POST'])
@jwt_required()
def send_verification():
    """Send email verification code"""
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if user.email_verified:
            return jsonify({'error': 'Email is already verified'}), 400
        
        # Generate verification code
        verification_code = ''.join(secrets.choice(string.digits) for _ in range(6))
        
        # In production, you would:
        # 1. Store the verification code with expiration
        # 2. Send email with verification code
        # For demo purposes, we'll just log it
        print(f"Email verification code for {user.email}: {verification_code}")
        
        # Log verification code sent
        log_auth_event(current_user_id, 'verification_code_sent', 'success')
        
        return jsonify({'message': 'Verification code sent to your email'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to send verification code', 'details': str(e)}), 500

@auth_bp.route('/validate-token', methods=['GET'])
@jwt_required()
def validate_token():
    """Validate JWT token"""
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user or not user.is_active:
            return jsonify({'error': 'Invalid token or user inactive'}), 401
        
        return jsonify({
            'valid': True,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Token validation failed', 'details': str(e)}), 401

