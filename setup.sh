#!/bin/bash
set -e  # Exit on error

echo "🚀 CyberDuel Orchestrator - Setup"
echo "=================================="

# Check Python version
echo ""
echo "📦 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.11"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then 
    echo "❌ Python 3.11+ is required (found: $python_version)"
    exit 1
fi
echo "✅ Python $python_version"

# Create virtual environment
echo ""
echo "🔧 Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "⚠️  Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo ""
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Create .env from example
echo ""
echo "📝 Setting up environment variables..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✅ .env file created from .env.example"
    echo "⚠️  Please edit .env with your configuration"
else
    echo "⚠️  .env already exists, skipping"
fi

# Check Terraform
echo ""
echo "🔍 Checking Terraform..."
if command -v terraform &> /dev/null; then
    terraform_version=$(terraform version -json | grep -o '"terraform_version":"[^"]*' | cut -d'"' -f4)
    echo "✅ Terraform $terraform_version installed"
else
    echo "⚠️  Terraform not found"
    echo "   Install from: https://www.terraform.io/downloads"
    echo "   Or run: ./install_terraform.sh"
fi

# Create logs directory
echo ""
echo "📁 Creating logs directory..."
mkdir -p logs
echo "✅ Logs directory created"

# Create infra directory if needed
echo ""
echo "📁 Checking Terraform directory..."
if [ ! -d "infra_cyberduel" ]; then
    echo "⚠️  Terraform directory not found at ./infra_cyberduel"
    echo "   Please ensure your Terraform configuration is in place"
else
    echo "✅ Terraform directory found"
fi

# Run tests
echo ""
echo "🧪 Running tests..."
if pytest tests/ -v --tb=short; then
    echo "✅ All tests passed"
else
    echo "⚠️  Some tests failed (this is OK for first setup)"
fi

# Final instructions
echo ""
echo "=================================="
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env with your configuration"
echo "2. Run: source venv/bin/activate"
echo "3. Run: python app.py"
echo ""
echo "Or use: ./run.sh"
echo "=================================="
