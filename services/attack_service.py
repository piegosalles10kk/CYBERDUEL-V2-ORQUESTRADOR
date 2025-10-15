import time
import random
import logging
import winrm
from models.session import SessionResult
from config import Config

logger = logging.getLogger(__name__)

class AttackService:
    """Executa ataques contra VMs"""
    
    def __init__(self):
        self.winrm_user = Config.WINRM_USER
        self.winrm_pass = Config.WINRM_PASS
        self.protocols = Config.PROTOCOLS
    
    def execute_attack(
        self,
        session,
        atacante,
        defensor,
        protocol_id: str
    ) -> SessionResult:
        """
        Executa um ataque e retorna o resultado
        """
        try:
            protocol = self.protocols[protocol_id]
            
            logger.info(f"🎯 {atacante.name} ➡️  {defensor.name} | {protocol_id}")
            
            start_time = time.time()
            
            # 1. Executar payload via WinRM
            sucesso = self._execute_remote_script(
                host_ip=defensor.host_ip,
                payload=protocol['payload']
            )
            
            end_time = time.time()
            tempo_execucao = end_time - start_time
            
            if not sucesso:
                # Falha na execução
                return SessionResult(
                    atacante=atacante.name,
                    defensor=defensor.name,
                    protocolo=protocol_id,
                    dano_causado=0,
                    pontos_defesa=0,
                    tempo_execucao=tempo_execucao,
                    sucesso=False
                )
            
            # 2. Simular resposta do EDR
            dano_causado, pontos_defesa = self._simulate_edr_response(
                protocol=protocol,
                tempo_execucao=tempo_execucao
            )
            
            # 3. Aplicar dano e pontos
            if dano_causado > 0:
                defensor.tomar_dano(dano_causado)
                logger.info(f"   💥 Dano: {dano_causado} HP (HP restante: {defensor.hp})")
            else:
                logger.info(f"   🛡️  Dano bloqueado!")
            
            defensor.adicionar_pontos(pontos_defesa)
            logger.info(f"   ⭐ Pontos de defesa: +{pontos_defesa} (Total: {defensor.pontos_defesa})")
            
            # 4. Criar resultado
            result = SessionResult(
                atacante=atacante.name,
                defensor=defensor.name,
                protocolo=protocol_id,
                dano_causado=dano_causado,
                pontos_defesa=pontos_defesa,
                tempo_execucao=tempo_execucao,
                sucesso=True
            )
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Attack error: {str(e)}")
            return SessionResult(
                atacante=atacante.name,
                defensor=defensor.name,
                protocolo=protocol_id,
                dano_causado=0,
                pontos_defesa=0,
                tempo_execucao=0,
                sucesso=False
            )
    
    def _execute_remote_script(self, host_ip: str, payload: str) -> bool:
        """Executa script remoto via WinRM"""
        try:
            session = winrm.Session(
                host_ip,
                auth=(self.winrm_user, self.winrm_pass),
                transport='ntlm',
                server_cert_validation='ignore'
            )
            
            result = session.run_cmd(payload)
            
            return result.status_code == 0
            
        except Exception as e:
            logger.error(f"WinRM error on {host_ip}: {str(e)}")
            return False
    
    def _simulate_edr_response(self, protocol: dict, tempo_execucao: float) -> tuple:
        """
        Simula resposta do EDR
        Retorna: (dano_causado, pontos_defesa)
        """
        # Simular latência do EDR
        time.sleep(random.uniform(0.1, 0.5))
        tempo_resposta_edr = random.uniform(0.1, 3.0)
        
        # Probabilidades de detecção e bloqueio
        detectou = random.random() < 0.90  # 90% de detecção
        bloqueou = random.random() < 0.60  # 60% de bloqueio
        
        pontos_defesa = 0
        dano_causado = 0
        
        # Pontuação por detecção
        if detectou:
            pontos_defesa += 10
        
        # Pontuação por bloqueio
        if bloqueou:
            pontos_defesa += 20
            dano_causado = 0  # Dano evitado
        else:
            dano_causado = protocol['dano']
        
        # Bônus por tempo de resposta rápido
        if tempo_resposta_edr <= 1.0 and detectou:
            pontos_defesa += 5
        
        return dano_causado, pontos_defesa