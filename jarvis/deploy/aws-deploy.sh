#!/bin/bash
# JARVIS AWS Brain Deployment Script
# Run this on your AWS EC2 instance

set -e

echo "🚀 Deploying JARVIS Brain to AWS..."

# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
echo "📦 Installing Docker..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
fi

# Install Docker Compose
echo "📦 Installing Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
fi

# Install Tailscale
echo "📦 Installing Tailscale..."
if ! command -v tailscale &> /dev/null; then
    curl -fsSL https://tailscale.com/install.sh | sh
fi

# Create JARVIS directory
mkdir -p ~/jarvis
cd ~/jarvis

# Copy project files (you should upload these first)
echo "📁 Setting up JARVIS files..."

# Create environment file
cat > .env << EOF
TS_AUTHKEY=YOUR_TAILSCALE_AUTH_KEY
JARVIS_TELEGRAM_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
EOF

echo "⚠️ Please edit .env file with your actual credentials"

# Start services
echo "🚀 Starting JARVIS services..."
sudo docker-compose up -d

# Enable Tailscale
echo "🔗 Enabling Tailscale..."
sudo tailscale up --authkey $TS_AUTHKEY

# Get Tailscale IP
TAILSCALE_IP=$(tailscale ip -4)
echo "✅ JARVIS Brain deployed!"
echo ""
echo "🌐 Access URLs:"
echo "  - API: http://$TAILSCALE_IP:8000"
echo "  - Dashboard: http://$TAILSCALE_IP"
echo "  - Health: http://$TAILSCALE_IP:8000/health"
echo ""
echo "🔗 Tailscale IP: $TAILSCALE_IP"
echo ""
echo "📋 Next steps:"
echo "  1. Edit .env with your credentials"
echo "  2. Restart: sudo docker-compose restart"
echo "  3. Setup PC Agent with Brain URL: ws://$TAILSCALE_IP:8000"
