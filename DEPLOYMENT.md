# 🚀 Production Deployment Guide

Guia completo para deploy do **CyberDuel Orchestrator** em produção.

---

## 📋 Requisitos do Servidor

### Hardware Mínimo
- **CPU:** 4 cores
- **RAM:** 8 GB
- **Disco:** 50 GB SSD
- **Rede:** 100 Mbps

### Software
- **OS:** Ubuntu 22.04 LTS (recomendado)
- **Python:** 3.11+
- **Terraform:** 1.6+
- **Nginx:** 1.18+ (opcional, para proxy reverso)
- **Systemd:** Para gerenciamento de serviço

---

## 🛠️ Opção 1: Deploy Manual (Systemd)

### 1. Preparar o Servidor

```bash
# Atualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar dependências
sudo apt install -y python3.11 python3.11-venv python3-pip nginx git wget unzip

# Criar usuário dedicado
sudo useradd -m -s /bin/bash cyberduel
sudo usermod -aG sudo cyberduel
```

### 2. Clonar e Configurar

```bash
# Logar como usuário cyberduel
sudo su - cyberduel

# Clonar repositório
git clone <repo-url> /home/cyberduel/orchestrator
cd /home/cyberduel/orchestrator

# Executar setup
make setup

# Configurar .env
nano .env
```

**Configurações importantes no `.env`:**
```env
SECRET_KEY=<generate-strong-random-key>
DEBUG=False
ALLOWED_ORIGINS=https://yourdomain.com
BACKEND_URL=https://api.yourdomain.com
BACKEND_API_KEY=<strong-secret-key>
```

### 3. Instalar Terraform

```bash
make install-terraform
```

### 4. Criar Serviço Systemd

```bash
sudo nano /etc/systemd/system/cyberduel-orchestrator.service
```

**Conteúdo:**
```ini
[Unit]
Description=CyberDuel Orchestrator API
After=network.target

[Service]
Type=notify
User=cyberduel
Group=cyberduel
WorkingDirectory=/home/cyberduel/orchestrator
Environment="PATH=/home/cyberduel/orchestrator/venv/bin"
ExecStart=/home/cyberduel/orchestrator/venv/bin/gunicorn \
    -w 4 \
    -b 0.0.0.0:5000 \
    --timeout 300 \
    --access-logfile /home/cyberduel/orchestrator/logs/access.log \
    --error-logfile /home/cyberduel/orchestrator/logs/error.log \
    --log-level info \
    app:app

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 5. Iniciar Serviço

```bash
# Recarregar systemd
sudo systemctl daemon-reload

# Habilitar na inicialização
sudo systemctl enable cyberduel-orchestrator

# Iniciar serviço
sudo systemctl start cyberduel-orchestrator

# Verificar status
sudo systemctl status cyberduel-orchestrator
```

### 6. Configurar Nginx (Proxy Reverso)

```bash
sudo nano /etc/nginx/sites-available/cyberduel-orchestrator
```

**Conteúdo:**
```nginx
upstream orchestrator {
    server 127.0.0.1:5000;
}

server {
    listen 80;
    server_name orchestrator.yourdomain.com;

    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name orchestrator.yourdomain.com;

    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/orchestrator.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/orchestrator.yourdomain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # Logs
    access_log /var/log/nginx/orchestrator-access.log;
    error_log /var/log/nginx/orchestrator-error.log;

    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # Proxy to Flask
    location / {
        proxy_pass http://orchestrator;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support (future)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        # Timeouts
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }

    # Health check endpoint (bypass auth)
    location /api/health {
        proxy_pass http://orchestrator;
        access_log off;
    }
}
```

**Ativar site:**
```bash
sudo ln -s /etc/nginx/sites-available/cyberduel-orchestrator /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 7. Configurar SSL (Let's Encrypt)

```bash
# Instalar Certbot
sudo apt install -y certbot python3-certbot-nginx

# Obter certificado
sudo certbot --nginx -d orchestrator.yourdomain.com

# Renovação automática já está configurada
```

---

## 🐳 Opção 2: Deploy com Docker

### 1. Preparar Servidor

```bash
# Instalar Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Instalar Docker Compose
sudo apt install -y docker-compose

# Adicionar usuário ao grupo docker
sudo usermod -aG docker $USER
newgrp docker
```

### 2. Deploy

```bash
# Clonar repositório
git clone <repo-url> /opt/cyberduel-orchestrator
cd /opt/cyberduel-orchestrator

# Configurar .env
cp .env.example .env
nano .env

# Build e start
make docker-up

# Verificar
docker ps
curl http://localhost:5000/api/health
```

### 3. Docker Compose Produção

**docker-compose.prod.yml:**
```yaml
version: '3.8'

services:
  orchestrator:
    build: .
    container_name: cyberduel-orchestrator
    restart: always
    ports:
      - "5000:5000"
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - DEBUG=False
      - BACKEND_URL=${BACKEND_URL}
      - BACKEND_API_KEY=${BACKEND_API_KEY}
    volumes:
      - ./infra_cyberduel:/app/infra_cyberduel
      - ./logs:/app/logs
      - /var/run/docker.sock:/var/run/docker.sock  # Se precisar do Docker
    networks:
      - cyberduel-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  nginx:
    image: nginx:alpine
    container_name: cyberduel-nginx
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certs:/etc/nginx/certs:ro
      - ./logs/nginx:/var/log/nginx
    depends_on:
      - orchestrator
    networks:
      - cyberduel-network

networks:
  cyberduel-network:
    driver: bridge
```

**Executar:**
```bash
docker-compose -f docker-compose.prod.yml up -d
```

---

## 📊 Monitoramento

### 1. Logs

```bash
# Systemd
sudo journalctl -u cyberduel-orchestrator -f

# Arquivos de log
tail -f /home/cyberduel/orchestrator/logs/orchestrator.log

# Docker
docker logs -f cyberduel-orchestrator
```

### 2. Métricas (Prometheus - Opcional)

**Instalar Prometheus Flask Exporter:**
```bash
pip install prometheus-flask-exporter
```

**Adicionar ao `app.py`:**
```python
from prometheus_flask_exporter import PrometheusMetrics

app = create_app()
metrics = PrometheusMetrics(app)
```

**Configurar Prometheus:**
```yaml
scrape_configs:
  - job_name: 'cyberduel-orchestrator'
    static_configs:
      - targets: ['localhost:5000']
```

### 3. Healthchecks

**Configurar monitoramento externo:**
```bash
# Healthchecks.io
curl https://hc-ping.com/your-uuid

# Uptimerobot
# Adicionar monitor para: https://orchestrator.yourdomain.com/api/health
```

---

## 🔒 Segurança

### 1. Firewall

```bash
# UFW
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### 2. Fail2Ban

```bash
sudo apt install -y fail2ban

# Configurar
sudo nano /etc/fail2ban/jail.local
```

**Conteúdo:**
```ini
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[nginx-http-auth]
enabled = true
port = http,https
logpath = /var/log/nginx/*error.log
```

### 3. Rotação de Logs

```bash
sudo nano /etc/logrotate.d/cyberduel-orchestrator
```

**Conteúdo:**
```
/home/cyberduel/orchestrator/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 cyberduel cyberduel
    sharedscripts
    postrotate
        systemctl reload cyberduel-orchestrator
    endscript
}
```

---

## 🔄 Atualizações

### Deploy de Nova Versão

```bash
# Systemd
cd /home/cyberduel/orchestrator
git pull
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart cyberduel-orchestrator

# Docker
cd /opt/cyberduel-orchestrator
git pull
docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up -d
```

### Zero-Downtime Deploy (Blue-Green)

```bash
# 1. Start green instance
docker-compose -f docker-compose.green.yml up -d

# 2. Health check
curl http://localhost:5001/api/health

# 3. Switch Nginx upstream
sudo nano /etc/nginx/sites-available/cyberduel-orchestrator
# Alterar porta de 5000 para 5001

# 4. Reload Nginx
sudo nginx -t && sudo systemctl reload nginx

# 5. Stop blue instance
docker-compose -f docker-compose.blue.yml down
```

---

## 🐛 Troubleshooting

### Service não inicia

```bash
# Verificar logs
sudo journalctl -u cyberduel-orchestrator -n 50

# Verificar permissões
ls -la /home/cyberduel/orchestrator

# Testar manualmente
cd /home/cyberduel/orchestrator
source venv/bin/activate
python app.py
```

### Erro 502 Bad Gateway

```bash
# Verificar se service está rodando
sudo systemctl status cyberduel-orchestrator

# Verificar porta
sudo netstat -tulpn | grep 5000

# Verificar Nginx
sudo nginx -t
```

### Alto uso de CPU/RAM

```bash
# Ver processos
top -u cyberduel

# Ajustar workers do Gunicorn
# Editar: /etc/systemd/system/cyberduel-orchestrator.service
# Mudar: -w 4 para -w 2

sudo systemctl daemon-reload
sudo systemctl restart cyberduel-orchestrator
```

---

## 📦 Backup

### Script de Backup

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backups/cyberduel"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup de configuração
cp /home/cyberduel/orchestrator/.env $BACKUP_DIR/.env.$DATE

# Backup de logs importantes
tar -czf $BACKUP_DIR/logs.$DATE.tar.gz /home/cyberduel/orchestrator/logs/

# Limpar backups antigos (manter últimos 7 dias)
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "Backup completed: $DATE"
```

**Cronjob:**
```bash
sudo crontab -e

# Backup diário às 3h
0 3 * * * /home/cyberduel/backup.sh
```

---

## ✅ Checklist de Produção

- [ ] Servidor configurado com firewall
- [ ] Service systemd criado e habilitado
- [ ] Nginx configurado como proxy reverso
- [ ] SSL/TLS configurado (Let's Encrypt)
- [ ] Logs rotacionados
- [ ] Monitoramento configurado
- [ ] Backups automáticos configurados
- [ ] Fail2Ban configurado
- [ ] .env com secrets fortes
- [ ] DEBUG=False
- [ ] Documentação atualizada
- [ ] Plano de disaster recovery

---

## 📞 Suporte

- Logs: `/home/cyberduel/orchestrator/logs/`
- Status: `sudo systemctl status cyberduel-orchestrator`
- Health: `https://orchestrator.yourdomain.com/api/health`