#!/bin/bash
# Deploy application to EC2 instance
# Usage: ./deploy.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Get Terraform outputs
cd "$SCRIPT_DIR"
PUBLIC_IP=$(terraform output -raw public_ip 2>/dev/null || echo "")
SSH_KEY=$(terraform output -raw ssh_key_file 2>/dev/null || echo "")

if [ -z "$PUBLIC_IP" ] || [ -z "$SSH_KEY" ]; then
    echo "Error: Terraform outputs not found. Run 'terraform apply' first."
    exit 1
fi

echo "=========================================="
echo "Deploying ThreadSnap to $PUBLIC_IP"
echo "=========================================="

# Wait for instance to be ready
echo "Waiting for instance to be ready..."
for i in {1..30}; do
    if ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 -i "$SSH_KEY" ubuntu@"$PUBLIC_IP" "test -f /opt/threadsnap/.ready" 2>/dev/null; then
        echo "Instance is ready!"
        break
    fi
    echo "  Waiting... ($i/30)"
    sleep 10
done

# Copy application files
echo "Copying application files..."
rsync -avz --exclude 'venv' --exclude '__pycache__' --exclude '.git' \
    --exclude 'terraform/*.pem' --exclude 'terraform/.terraform' \
    --exclude 'terraform/terraform.tfstate*' --exclude '.env' \
    --exclude '*.pyc' --exclude '*.pdf' --exclude '*.epub' \
    -e "ssh -i $SSH_KEY -o StrictHostKeyChecking=no" \
    "$PROJECT_DIR/" ubuntu@"$PUBLIC_IP":/tmp/threadsnap/

# Setup application on server
echo "Setting up application on server..."
ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no ubuntu@"$PUBLIC_IP" << 'REMOTE_SCRIPT'
set -e

# Move files to app directory
sudo rm -rf /opt/threadsnap/app
sudo mv /tmp/threadsnap /opt/threadsnap/app
sudo chown -R threadsnap:threadsnap /opt/threadsnap

# Switch to app user and setup
sudo -u threadsnap bash << 'APP_SETUP'
cd /opt/threadsnap/app

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn flask-cors

# Install Playwright and browser
pip install playwright
playwright install chromium --with-deps || true
APP_SETUP

# Create systemd service
sudo tee /etc/systemd/system/threadsnap.service > /dev/null << 'SERVICE'
[Unit]
Description=ThreadSnap - Twitter/X Converter
After=network.target

[Service]
User=threadsnap
Group=threadsnap
WorkingDirectory=/opt/threadsnap/app
Environment="PATH=/opt/threadsnap/app/venv/bin"
ExecStart=/opt/threadsnap/app/venv/bin/gunicorn --workers 2 --bind 127.0.0.1:5000 --timeout 120 web.app:app
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
SERVICE

# Configure Nginx
sudo tee /etc/nginx/sites-available/threadsnap > /dev/null << 'NGINX'
server {
    listen 80;
    server_name _;

    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
        proxy_connect_timeout 120s;
    }
}
NGINX

# Enable site
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/threadsnap /etc/nginx/sites-enabled/

# Start services
sudo systemctl daemon-reload
sudo systemctl enable threadsnap
sudo systemctl restart threadsnap
sudo systemctl restart nginx

echo "Deployment complete!"
REMOTE_SCRIPT

echo ""
echo "=========================================="
echo "Deployment successful!"
echo "=========================================="
echo ""
echo "Application URL: http://$PUBLIC_IP"
echo ""
echo "SSH access: ssh -i $SSH_KEY ubuntu@$PUBLIC_IP"
echo ""
echo "View logs: ssh -i $SSH_KEY ubuntu@$PUBLIC_IP 'sudo journalctl -u threadsnap -f'"
echo ""
