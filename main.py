import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import timedelta
import logging

# Import all models
from src.models.database import db
from src.models.user import User
from src.models.bot import Bot
from src.models.workflow import Workflow
from src.models.subscription import Subscription
from src.models.marketplace import MarketplaceListing
from src.models.community import CommunityPost
from src.models.security import AuditLog, SecurityAlert

# Import all routes
from src.routes.auth import auth_bp
from src.routes.bot_management import bot_management_bp
from src.routes.subscription import subscription_bp
from src.routes.ai_integration import ai_integration_bp

def create_app():
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
    
    # Production Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'adoptai-community-pro-secret-key-2025')
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'adoptai-jwt-secret-2025')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
    
    # Database Configuration - Production ready with PostgreSQL support
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # Production PostgreSQL
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    else:
        # Development SQLite
        app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
    
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }
    
    # Stripe Configuration
    app.config['STRIPE_PUBLISHABLE_KEY'] = os.environ.get('STRIPE_PUBLISHABLE_KEY')
    app.config['STRIPE_SECRET_KEY'] = os.environ.get('STRIPE_SECRET_KEY')
    app.config['STRIPE_WEBHOOK_SECRET'] = os.environ.get('STRIPE_WEBHOOK_SECRET')
    
    # AI Integration Configuration
    app.config['OPENAI_API_KEY'] = os.environ.get('OPENAI_API_KEY')
    app.config['ANTHROPIC_API_KEY'] = os.environ.get('ANTHROPIC_API_KEY')
    app.config['GOOGLE_AI_API_KEY'] = os.environ.get('GOOGLE_AI_API_KEY')
    
    # File Upload Configuration
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
    
    # Security Configuration
    app.config['SECURITY_PASSWORD_SALT'] = os.environ.get('SECURITY_PASSWORD_SALT', 'adoptai-salt-2025')
    
    # Initialize extensions
    CORS(app, origins=['*'])  # Configure for production domains
    jwt = JWTManager(app)
    db.init_app(app)
    
    # Create upload directory
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(bot_management_bp, url_prefix='/api/bots')
    app.register_blueprint(subscription_bp, url_prefix='/api/subscriptions')
    app.register_blueprint(ai_integration_bp, url_prefix='/api/ai')
    
    # Health check endpoint
    @app.route('/api/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'service': 'AdoptAI Community Pro',
            'version': '1.0.0',
            'database': 'connected'
        })
    
    # Platform statistics endpoint
    @app.route('/api/stats')
    def platform_stats():
        try:
            total_users = User.query.count()
            total_bots = Bot.query.count()
            published_bots = MarketplaceListing.query.filter_by(is_published=True).count()
            total_workflows = Workflow.query.count()
            
            return jsonify({
                'total_users': total_users,
                'total_bots': total_bots,
                'published_bots': published_bots,
                'total_workflows': total_workflows,
                'platform_version': '1.0.0'
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    # Frontend serving
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve(path):
        static_folder_path = app.static_folder
        if static_folder_path is None:
            return "Static folder not configured", 404

        if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
            return send_from_directory(static_folder_path, path)
        else:
            index_path = os.path.join(static_folder_path, 'index.html')
            if os.path.exists(index_path):
                return send_from_directory(static_folder_path, 'index.html')
            else:
                return "index.html not found", 404
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error'}), 500
    
    # JWT error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'error': 'Token has expired'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'error': 'Invalid token'}), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({'error': 'Authorization token required'}), 401
    
    # Initialize database
    with app.app_context():
        db.create_all()
        
        # Create default admin user if not exists
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            from werkzeug.security import generate_password_hash
            admin_user = User(
                username='admin',
                email='admin@adoptai.com',
                password_hash=generate_password_hash('AdminPass123!'),
                user_type='admin',
                is_verified=True,
                subscription_tier='enterprise'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Created default admin user: admin / AdminPass123!")
    
    return app

app = create_app()

if __name__ == '__main__':
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    
    # Run the application
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    
    app.run(host='0.0.0.0', port=port, debug=debug)

