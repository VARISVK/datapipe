# 🚀 Simple Manual Deployment Guide

## 📋 What You Need:
- ✅ Code pushed to GitHub (done)
- ✅ AWS EC2 instance with SSH access
- ✅ Your EC2 key file (.pem)

## 🎯 Step-by-Step Instructions:

### **FIRST TIME SETUP (Do Once):**

**1. Connect to EC2:**
```bash
ssh -i /path/to/your-key.pem ubuntu@YOUR-EC2-IP
```

**2. Clone your repository:**
```bash
git clone https://github.com/VARISVK/datapipe.git
cd datapipe/binance_realtime
```

**3. Run initial setup:**
```bash
chmod +x deploy_to_ec2.sh
./deploy_to_ec2.sh
```
*This installs Python, creates virtual environment, sets up systemd service*

**4. Test it works:**
```bash
curl http://localhost:8000/health
```

### **EVERY FUTURE UPDATE (Repeat This):**

**1. On your local PC - push changes:**
```bash
# Make your changes
git add .
git commit -m "Your changes"
git push origin main
```

**2. On EC2 - pull and deploy:**
```bash
ssh -i /path/to/your-key.pem ubuntu@YOUR-EC2-IP
cd datapipe/binance_realtime
./auto_deploy.sh
```

**3. Test it worked:**
```bash
curl http://YOUR-EC2-IP:8000/health
```

## 🔍 **What Actually Happens:**

### **First Time (`deploy_to_ec2.sh`):**
- Updates Ubuntu packages
- Installs Python 3, pip, virtual environment
- Creates Python virtual environment
- Installs your API dependencies (fastapi, uvicorn, etc.)
- Creates a systemd service (so API starts automatically)
- Configures firewall to allow port 8000
- **Does NOT** pull from GitHub (code already there from git clone)

### **Updates (`auto_deploy.sh`):**
- **Pulls latest code from GitHub** 📥
- Activates virtual environment
- Updates Python dependencies if needed
- Stops the API service
- Starts the API service with new code
- Tests if API is responding

## ⚡ **Quick Commands:**

**Deploy new changes:**
```bash
# Local: 
git push origin main

# EC2:
ssh ubuntu@YOUR-EC2-IP "cd datapipe/binance_realtime && ./auto_deploy.sh"
```

**Check if API is running:**
```bash
curl http://YOUR-EC2-IP:8000/health
```

**View API logs:**
```bash
ssh ubuntu@YOUR-EC2-IP "sudo journalctl -u binance-api.service -f"
```

## 🎉 **That's It!**

The process is:
1. **Code changes** → Push to GitHub
2. **Run auto_deploy.sh** on EC2 → Pulls your changes and restarts API
3. **API updated** → Serving new code with rate limiting and chunked downloads

No complex CI/CD needed - just a simple script that does `git pull` and service restart!