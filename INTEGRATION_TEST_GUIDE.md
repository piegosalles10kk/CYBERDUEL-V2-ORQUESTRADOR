# 🧪 Guia de Teste - Integração Backend ↔ Orchestrator

Este guia mostra como testar a integração completa entre o backend Node.js e o Orchestrator Python.

---

## 📋 Pré-requisitos

1. **Backend Node.js rodando** (`http://localhost:3000`)
2. **Orchestrator Python rodando** (`http://localhost:5000`)
3. **MongoDB rodando**
4. **Terraform configurado** (opcional para MVP)

---

## 🚀 Passo 1: Configurar Variáveis de Ambiente

### Backend Node.js (`.env`)

```env
# Adicionar:
ORCHESTRATOR_API_URL=http://localhost:5000
ORCHESTRATOR_API_KEY=test-secret-key-123
```

### Orchestrator Python (`.env`)

```env
BACKEND_URL=http://localhost:3000
BACKEND_API_KEY=test-secret-key-123
DEBUG=True
```

**⚠️ Use a MESMA chave em ambos!**

---

## 🧪 Passo 2: Testar Health Checks

### Backend Node.js

```bash
curl http://localhost:3000/health
```

**Esperado:**
```json
{
  "success": true,
  "message": "CyberDuel API is running"
}
```

### Orchestrator Python

```bash
curl http://localhost:5000/api/health
```

**Esperado:**
```json
{
  "success": true,
  "service": "CyberDuel Orchestrator",
  "status": "online"
}
```

---

## 🧪 Passo 3: Criar Usuário e EDRs

### 3.1 Registrar Usuário

```bash
curl -X POST http://localhost:3000/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@cyberduel.com",
    "password": "Test123!",
    "name": "Test User",
    "role": "admin"
  }'
```

**Salve o `token` retornado!**

### 3.2 Login

```bash
curl -X POST http://localhost:3000/api/v1/users/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@cyberduel.com",
    "password": "Test123!"
  }'
```

**Defina a variável:**
```bash
TOKEN="seu-token-aqui"
```

### 3.3 Criar EDR A (CrowdStrike)

```bash
curl -X POST http://localhost:3000/api/v1/edrs \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "CrowdStrike Falcon",
    "vendor": "CrowdStrike",
    "platform": "Windows",
    "status": "active",
    "description": "Test EDR A"
  }'
```

**Salve o `_id` retornado como `EDR_A_ID`**

### 3.4 Criar EDR B (Microsoft)

```bash
curl -X POST http://localhost:3000/api/v1/edrs \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Microsoft Defender",
    "vendor": "Microsoft",
    "platform": "Windows",
    "status": "active",
    "description": "Test EDR B"
  }'
```

**Salve o `_id` retornado como `EDR_B_ID`**

---

## 🧪 Passo 4: Criar Sessão de Batalha

### 4.1 Criar TestSession no MongoDB

```bash
curl -X POST http://localhost:3000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Test Battle 1",
    "description": "Integration test battle",
    "edrA": {
      "edrId": "'$EDR_A_ID'",
      "deploymentVariables": {}
    },
    "edrB": {
      "edrId": "'$EDR_B_ID'",
      "deploymentVariables": {}
    },
    "arenaConfig": {
      "weightClass": "standard",
      "attackProtocols": ["T1059_PowerShell", "T1027_Obfuscation"],
      "simultaneousAttacks": true
    }
  }'
```

**Salve o `_id` retornado como `SESSION_ID`**

**⚠️ Nota:** Se estiver usando o endpoint atualizado, ele já cria automaticamente a sessão no Orchestrator!

---

## 🧪 Passo 5: Provisionar Infraestrutura

```bash
curl -X POST http://localhost:3000/api/v1/sessions/$SESSION_ID/provision \
  -H "Authorization: Bearer $TOKEN"
```

**Esperado:**
```json
{
  "success": true,
  "message": "Infrastructure provisioning started"
}
```

### Monitorar Logs

**Backend Node.js:**
```
✅ [Orchestrator] Infrastructure ready: 507f1f77bcf86cd799439011
   VM A: 192.168.1.10
   VM B: 192.168.1.20
```

**Orchestrator Python:**
```
🚀 Starting infrastructure provisioning for a1b2c3d4-...
[Terraform] Running destroy...
[Terraform] Running apply...
✅ Infrastructure ready: a1b2c3d4-...
```

### Verificar Status

```bash
curl http://localhost:3000/api/v1/sessions/$SESSION_ID/status \
  -H "Authorization: Bearer $TOKEN"
```

**Esperado:**
```json
{
  "success": true,
  "data": {
    "status": "ready",
    "infrastructureReady": true,
    "edrA": {
      "vmIp": "192.168.1.10"
    },
    "edrB": {
      "vmIp": "192.168.1.20"
    }
  }
}
```

---

## 🧪 Passo 6: Iniciar Batalha

```bash
curl -X POST http://localhost:3000/api/v1/sessions/$SESSION_ID/start \
  -H "Authorization: Bearer $TOKEN"
```

**Esperado:**
```json
{
  "success": true,
  "message": "Session started"
}
```

### Monitorar em Tempo Real

**Terminal 1 - Logs do Backend:**
```bash
tail -f logs/backend.log
```

**Terminal 2 - Logs do Orchestrator:**
```bash
tail -f logs/orchestrator.log
```

**Esperado no Backend:**
```
⚔️  [Orchestrator] Attack: CrowdStrike Falcon ➡️ Microsoft Defender | T1059_PowerShell
   Dano: 25 | Pontos: 10
⚔️  [Orchestrator] Attack: Microsoft Defender ➡️ CrowdStrike Falcon | T1059_PowerShell
   Dano: 0 | Pontos: 30
...
🏆 [Orchestrator] Battle completed: 507f1f77bcf86cd799439011
   Winner: Microsoft Defender
```

**Esperado no Orchestrator:**
```
⚔️  Starting battle for a1b2c3d4-...
🎯 CrowdStrike Falcon ➡️ Microsoft Defender | T1059_PowerShell
   💥 Dano: 25 HP (HP restante: 75)
   ⭐ Pontos de defesa: +10 (Total: 10)
🎯 Microsoft Defender ➡️ CrowdStrike Falcon | T1059_PowerShell
   🛡️  Dano bloqueado!
   ⭐ Pontos de defesa: +30 (Total: 30)
...
🏆 Battle completed: a1b2c3d4-...
   Winner: Microsoft Defender
```

---

## 🧪 Passo 7: Obter Resultados

### Scores em Tempo Real

```bash
curl http://localhost:3000/api/v1/sessions/$SESSION_ID/live-scores \
  -H "Authorization: Bearer $TOKEN"
```

### Resumo Final

```bash
curl http://localhost:3000/api/v1/scores/session/$SESSION_ID/summary \
  -H "Authorization: Bearer $TOKEN"
```

**Esperado:**
```json
{
  "success": true,
  "data": [
    {
      "_id": "EDR_A_ID",
      "totalPoints": 45,
      "totalDamageDealt": 50,
      "totalDamageReceived": 25
    },
    {
      "_id": "EDR_B_ID",
      "totalPoints": 80,
      "totalDamageDealt": 25,
      "totalDamageReceived": 50
    }
  ]
}
```

### Logs Coletados

```bash
curl http://localhost:3000/api/v1/logs/session/$SESSION_ID \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🧪 Passo 8: Limpar Recursos

### Parar Batalha

```bash
curl -X POST http://localhost:3000/api/v1/sessions/$SESSION_ID/stop \
  -H "Authorization: Bearer $TOKEN"
```

### Deletar Sessão (com cleanup de VMs)

```bash
curl -X DELETE http://localhost:3000/api/v1/sessions/$SESSION_ID \
  -H "Authorization: Bearer $TOKEN"
```

**Isto irá:**
1. Chamar `DELETE /api/sessions/{id}` no Orchestrator
2. Executar `terraform destroy`
3. Remover sessão da memória

---

## 🐛 Troubleshooting

### Erro: "API Key required"

**Problema:** Orchestrator não está enviando API Key

**Solução:**
```python
# services/callback_service.py
self.headers = {
    'Content-Type': 'application/json',
    'X-API-Key': self.api_key  # Verificar se está definido
}
```

### Erro: "Session not found"

**Problema:** Sessão criada no MongoDB mas não no Orchestrator

**Solução:** Verificar logs e criar sessão manualmente:
```bash
curl -X POST http://localhost:5000/api/sessions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: test-secret-key-123" \
  -d '{...}'
```

### Erro: "WinRM connection failed"

**Problema:** VMs não estão acessíveis

**Solução:** 
1. Verificar IPs das VMs
2. Testar conectividade: `ping 192.168.1.10`
3. Verificar WinRM nas VMs: `winrm quickconfig`

### Erro: "Terraform not found"

**Solução:**
```bash
# Instalar Terraform
wget https://releases.hashicorp.com/terraform/1.6.0/terraform_1.6.0_linux_amd64.zip
unzip terraform_1.6.0_linux_amd64.zip
sudo mv terraform /usr/local/bin/
```

---

## 📊 Monitoramento Completo

### Script de Monitoramento

Crie `monitor.sh`:

```bash
#!/bin/bash
SESSION_ID=$1
TOKEN=$2

while true; do
  clear
  echo "=== CyberDuel Session Monitor ==="
  echo "Session ID: $SESSION_ID"
  echo ""
  
  # Status
  curl -s http://localhost:3000/api/v1/sessions/$SESSION_ID/status \
    -H "Authorization: Bearer $TOKEN" | jq '.data | {status, edrA: .edrA.currentHP, edrB: .edrB.currentHP}'
  
  echo ""
  echo "Refreshing in 3 seconds..."
  sleep 3
done
```

**Uso:**
```bash
chmod +x monitor.sh
./monitor.sh $SESSION_ID $TOKEN
```

---

## ✅ Checklist de Sucesso

- [ ] Ambos serviços rodando (Node.js + Python)
- [ ] Health checks passando
- [ ] Usuário e EDRs criados
- [ ] Sessão criada com sucesso
- [ ] Infraestrutura provisionada
- [ ] Callbacks recebidos no backend
- [ ] Batalha executada
- [ ] Resultados salvos no MongoDB
- [ ] Scores calculados corretamente
- [ ] Cleanup funcionando

---

## 🎉 Próximos Passos

1. **WebSocket:** Implementar streaming de resultados em tempo real
2. **UI Dashboard:** Criar interface visual para monitorar batalhas
3. **Métricas:** Adicionar Prometheus/Grafana
4. **Testes Automatizados:** Criar suite de testes E2E

---

## 📞 Suporte

- Logs detalhados: `logs/` em ambos os projetos
- Issues: GitHub Issues
- Documentação: README.md de cada projeto