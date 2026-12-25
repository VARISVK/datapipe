#!/bin/bash

# Deployment script for Binance Data API on AWS EC2
# Run this script on your EC2 instance to set up the API server

set -e  # Exit on any error

echo "🚀 Setting up Binance Data API on AWS EC2..."

# Update system packages
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install Python 3 and pip if not already installed
echo "🐍 Installing Python and pip..."
sudo apt install -y python3 python3-pip python3-venv

# Create virtual environment
echo "🏗️ Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
echo "📚 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p logs
mkdir -p data
mkdir -p downloads

# Set up firewall (if ufw is available)
if command -v ufw &> /dev/null; then
    echo "🔥 Configuring firewall..."
    sudo ufw allow OpenSSH  # before enabling, or the SSH session is locked out
    sudo ufw allow 8000/tcp
    sudo ufw --force enable
fi

# Create systemd service for auto-start (optional)
echo "⚙️ Creating systemd service..."
sudo tee /etc/systemd/system/binance-api.service > /dev/null <<EOF
[Unit]
Description=Binance Data API Server
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
Environment=PATH=$(pwd)/venv/bin
ExecStart=$(pwd)/venv/bin/python -m uvicorn api_server:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

# Enable and start the service
sudo systemctl daemon-reload
sudo systemctl enable binance-api.service

# Get EC2 public IP
echo "🌐 Getting EC2 public IP..."
PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "Unable to get public IP")
PRIVATE_IP=$(curl -s http://169.254.169.254/latest/meta-data/local-ipv4 2>/dev/null || echo "Unable to get private IP")

echo "✅ Setup completed successfully!"
echo ""
echo "🔧 Configuration Summary:"
echo "  - API server installed and configured"
echo "  - Virtual environment created: $(pwd)/venv"
echo "  - Systemd service created: binance-api.service"
echo "  - Firewall configured for port 8000"
echo ""
echo "📡 Network Information:"
echo "  - Public IP: $PUBLIC_IP"
echo "  - Private IP: $PRIVATE_IP"
echo "  - API Port: 8000"
echo ""
echo "🚀 To start the API server:"
echo "  sudo systemctl start binance-api.service"
echo ""
echo "📊 To check server status:"
echo "  sudo systemctl status binance-api.service"
echo ""
echo "🔍 To view logs:"
echo "  sudo journalctl -u binance-api.service -f"
echo ""
echo "🌍 API Endpoints (replace with your public IP):"
echo "  - Health: http://$PUBLIC_IP:8000/health"
echo "  - Docs: http://$PUBLIC_IP:8000/docs"
echo "  - Stats: http://$PUBLIC_IP:8000/stats"
echo ""
echo "⚠️ Security Reminder:"
echo "  - Configure AWS Security Group to allow port 8000"
echo "  - Consider restricting source IPs for production use"
echo "  - Monitor API usage and set up proper logging"
echo ""
echo "🎉 Ready to serve your Binance data via API!"