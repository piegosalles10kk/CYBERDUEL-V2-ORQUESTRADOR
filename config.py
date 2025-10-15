import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Configurações da aplicação"""
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # CORS
    ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS', 'http://localhost:3000').split(',')
    
    # Backend Node.js
    BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:3000')
    BACKEND_API_KEY = os.getenv('BACKEND_API_KEY', '')
    
    # WinRM
    WINRM_USER = os.getenv('WINRM_USER', 'adm')
    WINRM_PASS = os.getenv('WINRM_PASS', 'adm123')
    
    # Terraform
    TERRAFORM_DIR = os.getenv('TERRAFORM_DIR', './infra_cyberduel')
    TERRAFORM_TIMEOUT = int(os.getenv('TERRAFORM_TIMEOUT', '600'))
    
    # Arena
    MAX_HP = int(os.getenv('MAX_HP', '100'))
    NUM_ATAQUES = int(os.getenv('NUM_ATAQUES', '5'))
    
    # Sessões
    MAX_CONCURRENT_SESSIONS = int(os.getenv('MAX_CONCURRENT_SESSIONS', '5'))
    SESSION_TIMEOUT = int(os.getenv('SESSION_TIMEOUT', '3600'))
    
    # Protocolos MITRE
    PROTOCOLS = {
        "T1059_PowerShell": {
            "dano": 25,
            "descricao": "Execução de código via PowerShell.",
            "payload": "powershell.exe -Command \"Write-Host 'T1059 Attack Executed'; Start-Sleep -Seconds 1\""
        },
        "T1027_Obfuscation": {
            "dano": 10,
            "descricao": "Tentativa de ofuscação para Evasão EDR.",
            "payload": "powershell.exe -Command \"$encoded = 'V3JpdGUtSG9zdCAnTDEwMjcgaW5qZWN0ZWQhJw=='; IEX([System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($encoded)))\""
        },
        "T1021_LateralMove": {
            "dano": 35,
            "descricao": "Movimentação Lateral (Simulada).",
            "payload": "powershell.exe -Command \"Write-Host 'T1021 Lateral Move Attempted'\""
        },
        "T1117_DeleteFiles": {
            "dano": 15,
            "descricao": "Deleção de Shadow Copies/Logs.",
            "payload": "powershell.exe -Command \"Write-Host 'T1117 Delete Attempted'\""
        },
        "T1047_WMI": {
            "dano": 30,
            "descricao": "Execução Remota via WMI.",
            "payload": "powershell.exe -Command \"Write-Host 'T1047 WMI Executed'\""
        }
    }