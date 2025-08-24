#!/bin/bash

# AdoptAI Community Pro - Deployment Script
# This script deploys the complete AdoptAI Community Pro platform

set -e  # Exit on any error

echo "🚀 Starting AdoptAI Community Pro Deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    print_warning ".env file not found. Creating from .env.example..."
    if [ -f .env.example ]; then
        cp .env.example .env
        print_warning "Please edit .env file with your actual configuration values before continuing."
        print_warning "Press Enter to continue after editing .env file..."
        read
    else
        print_error ".env.example file not found. Cannot create .env file."
        exit 1
    fi
fi

# Create necessary directories
print_status "Creating necessary directories..."
mkdir -p logs uploads backups frontend/dist

# Set proper permissions
print_status "Setting proper permissions..."
chmod +x scripts/*.sh
chmod 755 logs uploads backups

# Build frontend if source exists
if [ -d "../adoptai-community-pro-frontend" ]; then
    print_status "Building frontend..."
    cd ../adoptai-community-pro-frontend
    
    # Install dependencies if node_modules doesn't exist
    if [ ! -d "node_modules" ]; then
        print_status "Installing frontend dependencies..."
        npm install
    fi
    
    # Build for production
    print_status "Building React app for production..."
    npm run build
    
    # Copy build to backend directory
    print_status "Copying frontend build to deployment directory..."
    cp -r dist/* ../adoptai-community-pro-production/frontend/dist/
    
    cd ../adoptai-community-pro-production
    print_success "Frontend built and copied successfully!"
else
    print_warning "Frontend source directory not found. Using existing build if available."
fi

# Pull latest images
print_status "Pulling latest Docker images..."
docker-compose pull

# Build custom images
print_status "Building custom Docker images..."
docker-compose build --no-cache

# Start services
print_status "Starting services..."
docker-compose up -d

# Wait for services to be healthy
print_status "Waiting for services to be healthy..."
sleep 30

# Check service health
print_status "Checking service health..."

# Check PostgreSQL
if docker-compose exec -T postgres pg_isready -U adoptai_user -d adoptai_community_pro > /dev/null 2>&1; then
    print_success "PostgreSQL is healthy"
else
    print_error "PostgreSQL is not healthy"
    docker-compose logs postgres
    exit 1
fi

# Check Redis
if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    print_success "Redis is healthy"
else
    print_error "Redis is not healthy"
    docker-compose logs redis
    exit 1
fi

# Check Backend
if curl -f http://localhost:5000/api/health > /dev/null 2>&1; then
    print_success "Backend API is healthy"
else
    print_error "Backend API is not healthy"
    docker-compose logs backend
    exit 1
fi

# Check Frontend
if curl -f http://localhost > /dev/null 2>&1; then
    print_success "Frontend is healthy"
else
    print_error "Frontend is not healthy"
    docker-compose logs frontend
    exit 1
fi

# Run database migrations
print_status "Running database migrations..."
docker-compose exec backend python -c "
from src.models.database import db
from src.main import app
with app.app_context():
    db.create_all()
    print('Database tables created successfully!')
"

print_success "🎉 AdoptAI Community Pro deployed successfully!"
echo ""
print_status "Access your application at:"
echo "  Frontend: http://localhost"
echo "  Backend API: http://localhost:5000"
echo "  API Documentation: http://localhost:5000/api/docs"
echo ""
print_status "To view logs:"
echo "  docker-compose logs -f"
echo ""
print_status "To stop the application:"
echo "  docker-compose down"
echo ""
print_status "To update the application:"
echo "  git pull && ./scripts/deploy.sh"
echo ""
print_warning "Remember to:"
echo "  1. Configure your domain name in .env"
echo "  2. Set up SSL certificates for production"
echo "  3. Configure your AI provider API keys"
echo "  4. Set up Stripe for payments"
echo "  5. Configure email settings"
echo ""
print_success "Deployment completed! 🚀"

