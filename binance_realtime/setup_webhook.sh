#!/bin/bash

# Webhook-based auto-deployment setup
# This creates a simple webhook server that listens for GitHub pushes

# Install webhook if not already installed
if ! command -v webhook &> /dev/null; then
    echo "Installing webhook..."
    sudo apt update
    sudo apt install -y webhook
fi

# Create webhook configuration
cat > /etc/webhook.conf <<EOF
[
  {
    "id": "binance-api-deploy",
    "execute-command": "/home/ubuntu/datapipe/binance_realtime/auto_deploy.sh",
    "command-working-directory": "/home/ubuntu/datapipe",
    "response-message": "Deployment triggered",
    "trigger-rule": {
      "and": [
        {
          "match": {
            "type": "payload-hash-sha1",
            "secret": "$WEBHOOK_SECRET",
            "parameter": {
              "source": "header",
              "name": "X-Hub-Signature"
            }
          }
        },
        {
          "match": {
            "type": "value",
            "value": "refs/heads/main",
            "parameter": {
              "source": "payload",
              "name": "ref"
            }
          }
        }
      ]
    }
  }
]
EOF

# Create systemd service for webhook
cat > /etc/systemd/system/github-webhook.service <<EOF
[Unit]
Description=GitHub Webhook Server
After=network.target

[Service]
Type=simple
User=ubuntu
ExecStart=/usr/bin/webhook -hooks /etc/webhook.conf -verbose -port 9000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

# Enable and start webhook service
sudo systemctl daemon-reload
sudo systemctl enable github-webhook.service
sudo systemctl start github-webhook.service

echo "Webhook server started on port 9000"
echo "Add this URL to your GitHub webhook: http://your-ec2-ip:9000/hooks/binance-api-deploy"
echo "Don't forget to:"
echo "1. Set WEBHOOK_SECRET environment variable"
echo "2. Open port 9000 in security group"
echo "3. Configure GitHub webhook with the secret"