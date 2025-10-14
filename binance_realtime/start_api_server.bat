@echo off
REM Startup script for Binance Data API Server (Windows)
REM This script should be run on your AWS EC2 instance if using Windows

echo Starting Binance Data API Server...

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

REM Install/upgrade requirements
echo Installing dependencies...
pip install -r requirements.txt

REM Start the API server
echo Starting FastAPI server on port 8000...
python -m uvicorn api_server:app --host 0.0.0.0 --port 8000 --reload

echo Server started! Access the API at:
echo - Health check: http://your-ec2-ip:8000/health
echo - API docs: http://your-ec2-ip:8000/docs
echo - Stats: http://your-ec2-ip:8000/stats