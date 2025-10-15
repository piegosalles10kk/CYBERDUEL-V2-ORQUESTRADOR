# ============================================
# Dockerfile
# ============================================
FROM python:3.11-slim

# Metadata
LABEL maintainer="CyberDuel Team"
LABEL description="CyberDuel Orchestrator API"

# Working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# Install Terraform
RUN wget https://releases.hashicorp.com/terraform/1.6.0/terraform_1.6.0_linux_amd64.zip \
    && unzip terraform_1.6.0_linux_amd64.zip \
    && mv terraform /usr/local/bin/ \
    && rm terraform_1.6.0_linux_amd64.zip

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:5000/api/health || exit 1

# Run with Gunicorn
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "--timeout", "300", "app:app"]


# ============================================
# docker-compose.yml
# ============================================
version: '3.8'

services:
  orchestrator:
    build: .
    container_name: cyberduel-orchestrator
    ports:
      - "5000:5000"
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - DEBUG=${DEBUG}
      - BACKEND_URL=${BACKEND_URL}
      - BACKEND_API_KEY=${BACKEND_API_KEY}
      - WINRM_USER=${WINRM_USER}
      - WINRM_PASS=${WINRM_PASS}
      - TERRAFORM_DIR=${TERRAFORM_DIR}
      - MAX_CONCURRENT_SESSIONS=${MAX_CONCURRENT_SESSIONS}
    volumes:
      - ./infra_cyberduel:/app/infra_cyberduel
      - ./logs:/app/logs
    restart: unless-stopped
    networks:
      - cyberduel-network

  # Backend Node.js (opcional - se quiser rodar junto)
  backend:
    image: node:18-alpine
    container_name: cyberduel-backend
    working_dir: /app
    command: npm start
    ports:
      - "3000:3000"
    environment:
      - PORT=3000
      - MONGODB_URI=${MONGODB_URI}
      - JWT_SECRET=${JWT_SECRET}
    volumes:
      - ../CyberDuel-V2:/app
    restart: unless-stopped
    networks:
      - cyberduel-network

networks:
  cyberduel-network:
    driver: bridge


# ============================================
# .dockerignore
# ============================================
__pycache__
*.pyc
*.pyo
*.pyd
.Python
venv/
.env
.git
.gitignore
*.log
.vscode/
.idea/
*.swp
logs/