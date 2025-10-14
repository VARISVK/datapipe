#!/bin/bash

# Startup script for Binance Data API Server
# This script should be run on your AWS EC2 instance

echo "Starting Binance Data API Server..."

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
fi

# Install/upgrade requirements
echo "Installing dependencies..."
pip install -r requirements.txt

# Start the API server
echo "Starting FastAPI server on port 8000..."
python -m uvicorn api_server:app --host 0.0.0.0 --port 8000 --reload

echo "Server started! Access the API at:"
echo "- Health check: http://your-ec2-ip:8000/health"
echo "- API docs: http://your-ec2-ip:8000/docs"
echo "- Stats: http://your-ec2-ip:8000/stats"