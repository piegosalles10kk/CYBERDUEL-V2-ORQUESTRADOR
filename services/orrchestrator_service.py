import uuid
import logging
import threading
from typing import Dict, List, Optional
from datetime import datetime
from models.session import BattleSession, Competitor, SessionStatus, SessionResult
from services.terraform_service import TerraformService
from services.attack_service import AttackService
from services.callback_service import CallbackService
from config import Config

logger = logging.getLogger(__name__)

class OrchestratorService:
    """Serviço principal de orquestração das batalhas"""
    
    def __init__(self):
        self.sessions: Dict[str, BattleSession] = {}
        self.terraform_service = TerraformService()
        self.attack_service = AttackService()
        self.callback_service = CallbackService()
        self._lock = threading.Lock()
    
    def create_session(
        self,
        mongo_session_id: str,
        edr_a_data: dict,
        edr_b_data: dict,
        arena_config: dict
    ) -> BattleSession:
        """Cria uma nova sessão de batalha"""
        
        with self._lock:
            # Verificar limite de sessões
            active_sessions = [s for s in self.sessions.values() 
                             if s.status not in [SessionStatus.COMPLETED, SessionStatus.FAILED]]
            
            if len(active_sessions) >= Config.MAX_CONCURRENT_SESSIONS:
                raise Exception(f"Maximum concurrent sessions ({Config.MAX_CONCURRENT_SESSIONS}) reached")
            
            # Gerar ID único
            session_id = str(uuid.uuid4())
            
            # Criar competidores
            competidor_a = Competitor(
                name=edr_a_data['name'],
                edr_id=edr_a_data['edr_id'],
                deployment_variables=edr_a_data.get('deployment_variables', {})
            )
            
            competidor_b = Competitor(
                name=edr_b_data['name'],
                edr_id=edr_b_data['edr_id'],
                deployment_variables=edr_b_data.get('deployment_variables', {})
            )
            
            # Criar sessão
            session = BattleSession(
                session_id=session_id,
                mongo_session_id=mongo_session_id,
                competidor_a=competidor_a,
                competidor_b=competidor_b,
                arena_config=arena_config
            )
            
            self.sessions[session_id] = session
            
            logger.info(f"📝 Session created: {session_id} (MongoDB: {mongo_session_id})")
            
            # Notificar backend
            self.callback_service.notify_session_created(session)
            
            return session
    
    def get_session(self, session_id: str) -> Optional[BattleSession]:
        """Retorna uma sessão pelo ID"""
        return self.sessions.get(session_id)
    
    def list_sessions(self) -> List[BattleSession]:
        """Lista todas as sessões"""
        return list(self.sessions.values())
    
    def provision_infrastructure(self, session_id: str):
        """Provisiona infraestrutura de forma assíncrona"""
        
        def _provision():
            try:
                session = self.sessions.get(session_id)
                if not session:
                    logger.error(f"Session {session_id} not found")
                    return
                
                logger.info(f"🚀 Starting infrastructure provisioning for {session_id}")
                session.status = SessionStatus.PROVISIONING
                
                # Notificar backend
                self.callback_service.notify_status_change(session)
                
                # Provisionar com Terraform
                vm_a_ip, vm_b_ip = self.terraform_service.provision(
                    session_id=session_id,
                    competidor_a=session.competidor_a,
                    competidor_b=session.competidor_b
                )
                
                # Atualizar IPs
                session.competidor_a.host_ip = vm_a_ip
                session.competidor_b.host_ip = vm_b_ip
                session.infrastructure_ready = True
                session.status = SessionStatus.READY
                
                logger.info(f"✅ Infrastructure ready: {session_id}")
                logger.info(f"   VM A: {vm_a_ip}")
                logger.info(f"   VM B: {vm_b_ip}")
                
                # Notificar backend
                self.callback_service.notify_infrastructure_ready(session)
                
            except Exception as e:
                logger.error(f"❌ Provisioning failed for {session_id}: {str(e)}")
                session.status = SessionStatus.FAILED
                session.add_error('critical', f"Provisioning failed: {str(e)}")
                self.callback_service.notify_error(session, str(e))
        
        # Executar em thread separada
        thread = threading.Thread(target=_provision, daemon=True)
        thread.start()
    
    def start_battle(self, session_id: str):
        """Inicia a batalha de forma assíncrona"""
        
        def _battle():
            try:
                session = self.sessions.get(session_id)
                if not session:
                    logger.error(f"Session {session_id} not found")
                    return
                
                logger.info(f"⚔️  Starting battle for {session_id}")
                session.status = SessionStatus.RUNNING
                session.started_at = datetime.now()
                
                # Notificar backend
                self.callback_service.notify_status_change(session)
                
                # Obter protocolos de ataque
                protocols = session.arena_config.get('attack_protocols', list(Config.PROTOCOLS.keys()))
                
                # Executar ataques
                for protocol_id in protocols:
                    # Verificar se sessão foi pausada/cancelada
                    if session.status not in [SessionStatus.RUNNING]:
                        logger.info(f"⏸️  Battle paused/stopped for {session_id}")
                        break
                    
                    # A -> B
                    result_ab = self.attack_service.execute_attack(
                        session=session,
                        atacante=session.competidor_a,
                        defensor=session.competidor_b,
                        protocol_id=protocol_id
                    )
                    session.add_result(result_ab)
                    
                    # Enviar resultado para backend
                    self.callback_service.send_attack_result(session, result_ab)
                    
                    # B -> A
                    result_ba = self.attack_service.execute_attack(
                        session=session,
                        atacante=session.competidor_b,
                        defensor=session.competidor_a,
                        protocol_id=protocol_id
                    )
                    session.add_result(result_ba)
                    
                    # Enviar resultado para backend
                    self.callback_service.send_attack_result(session, result_ba)
                    
                    # Verificar KO
                    if session.competidor_a.is_ko() or session.competidor_b.is_ko():
                        logger.info(f"💥 KO detected in {session_id}")
                        break
                
                # Finalizar
                session.status = SessionStatus.COMPLETED
                session.completed_at = datetime.now()
                
                winner = session.get_winner()
                logger.info(f"🏆 Battle completed: {session_id}")
                logger.info(f"   Winner: {winner}")
                logger.info(f"   HP: {session.competidor_a.name}={session.competidor_a.hp}, "
                          f"{session.competidor_b.name}={session.competidor_b.hp}")
                
                # Notificar backend
                self.callback_service.notify_battle_completed(session)
                
            except Exception as e:
                logger.error(f"❌ Battle failed for {session_id}: {str(e)}")
                session.status = SessionStatus.FAILED
                session.add_error('critical', f"Battle failed: {str(e)}")
                self.callback_service.notify_error(session, str(e))
        
        # Executar em thread separada
        thread = threading.Thread(target=_battle, daemon=True)
        thread.start()
    
    def pause_battle(self, session_id: str):
        """Pausa a batalha"""
        session = self.sessions.get(session_id)
        if session and session.status == SessionStatus.RUNNING:
            # Implementar lógica de pausa se necessário
            logger.info(f"⏸️  Battle paused: {session_id}")
    
    def stop_battle(self, session_id: str):
        """Para a batalha"""
        session = self.sessions.get(session_id)
        if session:
            session.status = SessionStatus.CANCELLED
            session.completed_at = datetime.now()
            logger.info(f"🛑 Battle stopped: {session_id}")
            
            # Notificar backend
            self.callback_service.notify_status_change(session)
    
    def delete_session(self, session_id: str):
        """Remove sessão e libera recursos"""
        session = self.sessions.get(session_id)
        if session:
            # Destruir infraestrutura se existir
            if session.infrastructure_ready:
                try:
                    self.terraform_service.destroy(session_id)
                except Exception as e:
                    logger.error(f"Error destroying infrastructure: {str(e)}")
            
            # Remover da memória
            del self.sessions[session_id]
            logger.info(f"🗑️  Session deleted: {session_id}")