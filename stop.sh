#!/bin/bash

echo "🛑 Stopping CyberDuel Orchestrator..."

# Kill Flask process
pkill -f "python app.py" || true
pkill -f "gunicorn.*app:app" || true

# Stop Docker containers
if command -v docker-compose &> /dev/null; then
    docker-compose down
fi

echo "✅ Services stopped"


# ============================================
# logs.sh - View logs
# ============================================
#!/bin/bash

MODE=${1:-app}

case $MODE in
    app)
        tail -f logs/orchestrator.log
        ;;
    
    terraform)
        tail -f logs/terraform.log
        ;;
    
    all)
        tail -f logs/*.log
        ;;
    
    *)
        echo "Usage: ./logs.sh [type]"
        echo ""
        echo "Types:"
        echo "  app       - Application logs (default)"
        echo "  terraform - Terraform logs"
        echo "  all       - All logs"
        ;;
esac


# ============================================
# Make scripts executable
# ============================================
# chmod +x setup.sh
# chmod +x run.sh
# chmod +x install_terraform.sh
# chmod +x stop.sh
# chmod +x logs.sh