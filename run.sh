#!/bin/bash
set -e

echo "🎮 CyberDuel Orchestrator"
echo "=========================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "   Run: ./setup.sh"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check environment file
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found!"
    echo "   Copying from .env.example..."
    cp .env.example .env
fi

# Parse command line arguments
MODE=${1:-dev}

case $MODE in
    dev)
        echo "🔧 Running in DEVELOPMENT mode..."
        python app.py
        ;;
    
    prod)
        echo "🚀 Running in PRODUCTION mode (Gunicorn)..."
        WORKERS=${2:-4}
        gunicorn -w $WORKERS -b 0.0.0.0:5000 --timeout 300 app:app
        ;;
    
    test)
        echo "🧪 Running TESTS..."
        pytest tests/ -v --tb=short --cov=. --cov-report=html
        echo ""
        echo "Coverage report: htmlcov/index.html"
        ;;
    
    docker)
        echo "🐳 Running with DOCKER..."
        docker-compose up -d
        echo "✅ Orchestrator running at http://localhost:5000"
        ;;
    
    *)
        echo "Usage: ./run.sh [mode]"
        echo ""
        echo "Modes:"
        echo "  dev      - Development mode (default)"
        echo "  prod     - Production mode with Gunicorn"
        echo "  test     - Run tests with coverage"
        echo "  docker   - Run with Docker Compose"
        ;;
esac


# ============================================
# install_terraform.sh - Terraform installation
# ============================================
#!/bin/bash

set -e

echo "📦 Installing Terraform..."

# Detect OS
OS=$(uname -s | tr '[:upper:]' '[:lower:]')
ARCH=$(uname -m)

case $ARCH in
    x86_64)
        ARCH="amd64"
        ;;
    aarch64)
        ARCH="arm64"
        ;;
esac

TERRAFORM_VERSION="1.6.0"
DOWNLOAD_URL="https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/terraform_${TERRAFORM_VERSION}_${OS}_${ARCH}.zip"

echo "OS: $OS"
echo "Architecture: $ARCH"
echo "Downloading from: $DOWNLOAD_URL"

# Download
wget $DOWNLOAD_URL -O terraform.zip

# Extract
unzip -o terraform.zip

# Install
sudo mv terraform /usr/local/bin/

# Cleanup
rm terraform.zip

# Verify
terraform version

echo "✅ Terraform installed successfully!"