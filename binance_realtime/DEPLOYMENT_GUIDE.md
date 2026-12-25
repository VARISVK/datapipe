# 🚀 Deployment Guide: From GitHub to AWS EC2

This guide covers three different approaches to deploy your Binance API from GitHub to AWS EC2.

## 📋 Prerequisites

- ✅ Python 3.10 or newer on the instance (Ubuntu 22.04 or later)
- ✅ `API_KEY` set in `binance_realtime/.env` if port 8000 is reachable from the internet
1. ✅ Code pushed to GitHub (completed)
2. ✅ AWS EC2 instance running
3. ✅ SSH access to EC2 instance
4. ✅ Git installed on EC2

## 🎯 Deployment Options

### Option 1: Manual Deployment (Quick Start) ⭐ **RECOMMENDED**

**On your EC2 instance:**

```bash
# 1. Clone repository (first time only)
git clone https://github.com/VARISVK/datapipe.git
cd datapipe/binance_realtime

# 2. Run deployment script
chmod +x deploy_to_ec2.sh
./deploy_to_ec2.sh

# 3. For future updates, use auto-deploy
chmod +x auto_deploy.sh
./auto_deploy.sh
```

**Pros:** Simple, quick setup, full control  
**Cons:** Manual process for updates

---

### Option 2: GitHub Actions CI/CD (Professional) 🏗️

**Note:** GitHub only runs workflows from `.github/workflows/` at the repository root. The file
here is in `binance_realtime/.github/workflows/`, so it stays inactive until you move it. Once
moved, every push to `main` deploys.

**Setup Steps:**

1. **Add GitHub Secrets** (Repository Settings → Secrets and variables → Actions):
   ```
   EC2_HOST: your-ec2-public-ip
   EC2_USERNAME: ubuntu
   EC2_SSH_KEY: your-private-key-content
   EC2_PORT: 22
   ```

2. **On EC2, ensure repository exists:**
   ```bash
   git clone https://github.com/VARISVK/datapipe.git ~/datapipe
   cd ~/datapipe/binance_realtime
   ./deploy_to_ec2.sh  # Initial setup
   ```

3. **Move the workflow to the repository root:**
   ```bash
   mkdir -p .github/workflows
   git mv binance_realtime/.github/workflows/deploy.yml .github/workflows/
   git commit -m "ci: enable deployment workflow"
   git push origin main
   ```

**Features:**
- ✅ Automatic deployment on every push
- ✅ Syntax validation before deployment
- ✅ Deployment notifications

**Pros:** Fully automated, professional, includes testing  
**Cons:** Requires GitHub secrets configuration

---

### Option 3: Webhook Auto-Deploy (Instant) ⚡

**Setup on EC2:**

```bash
# 1. Generate a secret and keep it in your password manager
export WEBHOOK_SECRET=$(openssl rand -hex 32)

# 2. Setup webhook server
cd datapipe/binance_realtime
chmod +x setup_webhook.sh
sudo WEBHOOK_SECRET="$WEBHOOK_SECRET" ./setup_webhook.sh

# 3. Open port 9000 in security group
```

**Configure GitHub Webhook:**
1. Go to GitHub repo → Settings → Webhooks → Add webhook
2. Payload URL: `http://your-ec2-ip:9000/hooks/binance-api-deploy`
3. Content type: `application/json`
4. Secret: Use the generated WEBHOOK_SECRET
5. Events: Just the push event

**Pros:** Instant deployment, no GitHub Actions needed  
**Cons:** Additional server setup, requires webhook secret management

---

## 🎯 **RECOMMENDED WORKFLOW**

### For Getting Started (Today):
```bash
# On EC2:
git clone https://github.com/VARISVK/datapipe.git
cd datapipe/binance_realtime
./deploy_to_ec2.sh
```

### For Future Updates:
```bash
# On EC2 (whenever you want to update):
./auto_deploy.sh
```

### For Production (Later):
Set up GitHub Actions for automated deployment.

---

## 🔧 Step-by-Step Instructions

### 1. Initial EC2 Setup

**Connect to your EC2 instance:**
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

**Clone and setup:**
```bash
# Clone repository
git clone https://github.com/VARISVK/datapipe.git
cd datapipe/binance_realtime

# Make scripts executable
chmod +x *.sh

# Run initial deployment
./deploy_to_ec2.sh
```

### 2. Verify Deployment

**Check service status:**
```bash
sudo systemctl status binance-api.service
```

**Test API:**
```bash
curl http://localhost:8000/health
curl http://localhost:8000/stats
```

**View logs:**
```bash
sudo journalctl -u binance-api.service -f
```

### 3. Configure Security Group

**Add inbound rules:**
- Port 8000 (API server)
- Port 9000 (webhook server, if using Option 3)
- Source: your IP only

### 4. Future Updates

**Method A - Manual:**
```bash
ssh ubuntu@your-ec2-ip
cd datapipe/binance_realtime
./auto_deploy.sh
```

**Method B - Automated (GitHub Actions):**
Just push to main branch, deployment happens automatically.

**Method C - Webhook:**
Push to GitHub, webhook triggers automatic deployment.

---

## 🔍 Troubleshooting

### Service Won't Start
```bash
# Check logs
sudo journalctl -u binance-api.service -n 50

# Check port usage
sudo lsof -i :8000

# Restart service
sudo systemctl restart binance-api.service
```

### API Not Accessible
```bash
# Check if service is running
curl http://localhost:8000/health

# Check security group allows port 8000
# Check if public IP is correct
curl http://169.254.169.254/latest/meta-data/public-ipv4
```

### Database Issues
```bash
# Check database file exists
ls -la data/

# Check database permissions
sudo chown -R ubuntu:ubuntu data/

# Check disk space
df -h
```

---

## 📊 Monitoring & Maintenance

### Monitor API Health
```bash
# Health check
curl http://your-ec2-ip:8000/health

# View real-time logs
sudo journalctl -u binance-api.service -f

# Check system resources
htop
```

### Backup Strategy
```bash
# Backup database
cp data/binance_data.db backups/binance_data_$(date +%Y%m%d).db

# Backup logs
tar -czf logs_backup_$(date +%Y%m%d).tar.gz logs/
```

---

## 🎉 What You Get

After successful deployment:

✅ **API Server** running on port 8000  
✅ **Auto-restart** on failure (systemd service)  
✅ **Rate limiting** (20 req/min for data endpoints)  
✅ **Interactive docs** at `http://your-ec2-ip:8000/docs`  
✅ **Health monitoring** at `http://your-ec2-ip:8000/health`  
✅ **Statistics endpoint** at `http://your-ec2-ip:8000/stats`  
✅ **Chunked data downloads** via API client  
✅ **CSV export** functionality  

---

## 🚀 Next Steps

1. **Deploy using Option 1** (manual) to get started quickly
2. **Test the API** from your local PC using the client
3. **Set up GitHub Actions** (Option 2) for production automation
4. **Monitor and optimize** based on usage patterns

The API is now ready to serve your Binance data with proper rate limiting and efficient chunked downloads!