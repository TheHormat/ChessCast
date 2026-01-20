#!/bin/bash

# ChessCast Deployment Script for DigitalOcean

set -e

echo "🚀 ChessCast Deployment"

# Update system
echo "📦 Updating system..."
apt-get update && apt-get upgrade -y

# Install Docker if not present
if ! command -v docker &> /dev/null; then
    echo "🐳 Installing Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    rm get-docker.sh
fi

# Install Docker Compose if not present
if ! command -v docker-compose &> /dev/null; then
    echo "🐳 Installing Docker Compose..."
    apt-get install -y docker-compose-plugin
fi

# Create app directory
mkdir -p /opt/chesscast
cd /opt/chesscast

# Check for .env file
if [ ! -f .env ]; then
    echo "⚠️  .env file not found!"
    echo "Create .env file with your credentials first."
    echo "Copy .env.example and fill in your values."
    exit 1
fi

# Pull latest code (if using git)
if [ -d .git ]; then
    echo "📥 Pulling latest code..."
    git pull origin main
fi

# Build and start containers
echo "🔨 Building and starting containers..."
docker compose down --remove-orphans 2>/dev/null || true
docker compose build --no-cache
docker compose up -d

# Show status
echo ""
echo "✅ Deployment complete!"
echo ""
docker compose ps
echo ""
echo "📋 Useful commands:"
echo "  docker compose logs -f bot    # View bot logs"
echo "  docker compose logs -f db     # View database logs"
echo "  docker compose restart bot    # Restart bot"
echo "  docker compose down           # Stop all services"
