import subprocess
import json
import logging
import os
from config import Config

logger = logging.getLogger(__name__)

class TerraformService:
    """Gerencia provisionamento de infraestrutura com Terraform"""
    
    def __init__(self):
        self.terraform_dir = Config.TERRAFORM_DIR
        self.timeout = Config.TERRAFORM_TIMEOUT
    
    def provision(self, session_id: str, competidor_a, competidor_b) -> tuple:
        """
        Provisiona VMs para uma sessão
        Retorna: (ip_vm_a, ip_vm_b)
        """
        try:
            logger.info(f"[Terraform] Starting provision for session {session_id}")
            
            # 1. Destroy anterior (se houver)
            self._run_destroy()
            
            # 2. Apply
            self._run_apply()
            
            # 3. Capturar IPs dos outputs
            ip_a, ip_b = self._get_outputs()
            
            logger.info(f"[Terraform] Provision complete: VM_A={ip_a}, VM_B={ip_b}")
            
            return ip_a, ip_b
            
        except subprocess.TimeoutExpired:
            raise Exception(f"Terraform timed out after {self.timeout}s")
        except Exception as e:
            logger.error(f"[Terraform] Error: {str(e)}")
            raise
    
    def destroy(self, session_id: str):
        """Destrói infraestrutura de uma sessão"""
        try:
            logger.info(f"[Terraform] Destroying infrastructure for {session_id}")
            self._run_destroy()
            logger.info(f"[Terraform] Destroy complete")
        except Exception as e:
            logger.error(f"[Terraform] Destroy error: {str(e)}")
            raise
    
    def _run_destroy(self):
        """Executa terraform destroy"""
        logger.info("[Terraform] Running destroy...")
        
        result = subprocess.run(
            ["terraform", "destroy", "-auto-approve"],
            cwd=self.terraform_dir,
            capture_output=True,
            text=True,
            timeout=self.timeout
        )
        
        if result.returncode != 0:
            logger.warning(f"[Terraform] Destroy had warnings: {result.stderr}")
    
    def _run_apply(self):
        """Executa terraform apply"""
        logger.info("[Terraform] Running apply...")
        
        result = subprocess.run(
            ["terraform", "apply", "-auto-approve"],
            cwd=self.terraform_dir,
            capture_output=True,
            text=True,
            timeout=self.timeout
        )
        
        if result.returncode != 0:
            raise Exception(f"Terraform apply failed: {result.stderr}")
    
    def _get_outputs(self) -> tuple:
        """Captura IPs dos outputs do Terraform"""
        logger.info("[Terraform] Getting outputs...")
        
        result = subprocess.run(
            ["terraform", "output", "-json"],
            cwd=self.terraform_dir,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            raise Exception(f"Failed to get outputs: {result.stderr}")
        
        outputs = json.loads(result.stdout)
        
        ip_a = outputs.get('ip_competidor_a', {}).get('value')
        ip_b = outputs.get('ip_competidor_b', {}).get('value')
        
        if not ip_a or not ip_b:
            raise Exception("Could not retrieve IPs from Terraform outputs")
        
        return ip_a, ip_b