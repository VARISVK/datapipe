#!/bin/bash

# Auto-deploy script for Binance Data API
# This script pulls latest code from GitHub and restarts the API server
# Place this script on your EC2 instance and run it manually or via cron

set -e

echo "🔄 Starting auto-deployment..."

# Configuration
REPO_DIR="/home/ubuntu/datapipe"  # Adjust this path
API_DIR="$REPO_DIR/binance_realtime"
SERVICE_NAME="binance-api"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if we're in the right directory
if [ ! -d "$REPO_DIR" ]; then
    print_error "Repository directory not found: $REPO_DIR"
    print_error "Please clone the repository first:"
    print_error "git clone https://github.com/VARISVK/datapipe.git $REPO_DIR"
    exit 1
fi

cd "$REPO_DIR"

# Backup current state
print_status "Creating backup..."
(umask 077 && cp -r "$API_DIR" "/tmp/binance_api_backup_$(date +%Y%m%d_%H%M%S)") || true  # holds .env

# Pull latest changes
print_status "Pulling latest changes from GitHub..."
git fetch origin
git reset --hard origin/main

# Check if API files exist
if [ ! -f "$API_DIR/api_server.py" ]; then
    print_error "API server file not found after pull!"
    exit 1
fi

# Navigate to API directory
cd "$API_DIR"

# Activate virtual environment
print_status "Activating virtual environment..."
if [ -d "venv" ]; then
    source venv/bin/activate
else
    print_warning "Virtual environment not found, creating one..."
    python3 -m venv venv
    source venv/bin/activate
fi

# Update dependencies
print_status "Installing/updating dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Stop existing service if running
print_status "Stopping existing API service..."
if systemctl is-active --quiet "$SERVICE_NAME"; then
    sudo systemctl stop "$SERVICE_NAME"
    print_status "Service stopped"
else
    print_warning "Service was not running"
fi

# Wait a moment for graceful shutdown
sleep 2

# Check if any process is still using port 8000
if lsof -ti:8000 >/dev/null 2>&1; then
    print_warning "Port 8000 still in use, killing processes..."
    sudo lsof -ti:8000 | xargs sudo kill -9 || true
    sleep 1
fi

# Start the service
print_status "Starting API service..."
sudo systemctl start "$SERVICE_NAME"

# Wait for service to start
sleep 3

# Check if service started successfully
if systemctl is-active --quiet "$SERVICE_NAME"; then
    print_status "✅ Service started successfully!"
    
    # Test the API
    print_status "Testing API health..."
    if curl -f -s http://localhost:8000/health >/dev/null; then
        print_status "✅ API health check passed!"
    else
        print_warning "⚠️ API health check failed, but service is running"
    fi
else
    print_error "❌ Failed to start service!"
    print_error "Check logs with: sudo journalctl -u $SERVICE_NAME -f"
    exit 1
fi

# Show service status
print_status "Service status:"
sudo systemctl status "$SERVICE_NAME" --no-pager -l

# Get public IP
PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "localhost")

echo ""
print_status "🎉 Deployment completed successfully!"
print_status "API is available at:"
print_status "  - Health: http://$PUBLIC_IP:8000/health"
print_status "  - Docs: http://$PUBLIC_IP:8000/docs"
print_status "  - Stats: http://$PUBLIC_IP:8000/stats"
echo ""
print_status "To monitor logs: sudo journalctl -u $SERVICE_NAME -f"