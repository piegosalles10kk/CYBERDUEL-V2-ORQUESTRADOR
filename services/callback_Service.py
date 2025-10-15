import requests
import logging
from config import Config

logger = logging.getLogger(__name__)

class CallbackService:
    """Serviço para comunicação com o backend Node.js"""
    
    def __init__(self):
        self.backend_url = Config.BACKEND_URL
        self.api_key = Config.BACKEND_API_KEY
        self.headers = {
            'Content-Type': 'application/json',
            'X-API-Key': self.api_key
        }
    
    def notify_session_created(self, session):
        """Notifica criação de sessão"""
        try:
            url = f"{self.backend_url}/api/v1/orchestrator/session-created"
            
            data = {
                'session_id': session.session_id,
                'mongo_session_id': session.mongo_session_id,
                'status': session.status.value,
                'created_at': session.created_at.isoformat()
            }
            
            self._post(url, data)
            
        except Exception as e:
            logger.error(f"Error notifying session created: {str(e)}")
    
    def notify_status_change(self, session):
        """Notifica mudança de status"""
        try:
            url = f"{self.backend_url}/api/v1/orchestrator/status-change"
            
            data = {
                'session_id': session.session_id,
                'mongo_session_id': session.mongo_session_id,
                'status': session.status.value,
                'timestamp': session.created_at.isoformat()
            }
            
            self._post(url, data)
            
        except Exception as e:
            logger.error(f"Error notifying status change: {str(e)}")
    
    def notify_infrastructure_ready(self, session):
        """Notifica que infraestrutura está pronta"""
        try:
            url = f"{self.backend_url}/api/v1/orchestrator/infrastructure-ready"
            
            data = {
                'session_id': session.session_id,
                'mongo_session_id': session.mongo_session_id,
                'vm_ips': {
                    'edr_a': session.competidor_a.host_ip,
                    'edr_b': session.competidor_b.host_ip
                }
            }
            
            self._post(url, data)
            
        except Exception as e:
            logger.error(f"Error notifying infrastructure ready: {str(e)}")
    
    def send_attack_result(self, session, result):
        """Envia resultado de ataque para o backend processar"""
        try:
            url = f"{self.backend_url}/api/v1/orchestrator/attack-result"
            
            # Determinar IDs dos EDRs
            atacante_edr_id = (session.competidor_a.edr_id 
                             if result.atacante == session.competidor_a.name 
                             else session.competidor_b.edr_id)
            
            defensor_edr_id = (session.competidor_a.edr_id 
                             if result.defensor == session.competidor_a.name 
                             else session.competidor_b.edr_id)
            
            data = {
                'session_id': session.session_id,
                'mongo_session_id': session.mongo_session_id,
                'atacante': {
                    'name': result.atacante,
                    'edr_id': atacante_edr_id
                },
                'defensor': {
                    'name': result.defensor,
                    'edr_id': defensor_edr_id,
                    'hp': (session.competidor_a.hp 
                          if result.defensor == session.competidor_a.name 
                          else session.competidor_b.hp),
                    'pontos_defesa': (session.competidor_a.pontos_defesa 
                                    if result.defensor == session.competidor_a.name 
                                    else session.competidor_b.pontos_defesa)
                },
                'protocolo': result.protocolo,
                'dano_causado': result.dano_causado,
                'pontos_defesa': result.pontos_defesa,
                'tempo_execucao': result.tempo_execucao,
                'timestamp': result.timestamp.isoformat()
            }
            
            self._post(url, data)
            
        except Exception as e:
            logger.error(f"Error sending attack result: {str(e)}")
    
    def notify_battle_completed(self, session):
        """Notifica conclusão da batalha"""
        try:
            url = f"{self.backend_url}/api/v1/orchestrator/battle-completed"
            
            data = {
                'session_id': session.session_id,
                'mongo_session_id': session.mongo_session_id,
                'winner': session.get_winner(),
                'final_state': {
                    'edr_a': session.competidor_a.to_dict(),
                    'edr_b': session.competidor_b.to_dict()
                },
                'completed_at': session.completed_at.isoformat()
            }
            
            self._post(url, data)
            
        except Exception as e:
            logger.error(f"Error notifying battle completed: {str(e)}")
    
    def notify_error(self, session, error_message: str):
        """Notifica erro crítico"""
        try:
            url = f"{self.backend_url}/api/v1/orchestrator/error"
            
            data = {
                'session_id': session.session_id,
                'mongo_session_id': session.mongo_session_id,
                'error': error_message,
                'timestamp': session.created_at.isoformat()
            }
            
            self._post(url, data)
            
        except Exception as e:
            logger.error(f"Error notifying error: {str(e)}")
    
    def _post(self, url: str, data: dict):
        """Envia POST request para o backend"""
        try:
            response = requests.post(
                url,
                json=data,
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code not in [200, 201, 202]:
                logger.warning(f"Backend returned {response.status_code}: {response.text}")
            else:
                logger.debug(f"✅ Callback sent to {url}")
                
        except requests.Timeout:
            logger.error(f"Timeout calling {url}")
        except Exception as e:
            logger.error(f"Error calling {url}: {str(e)}")