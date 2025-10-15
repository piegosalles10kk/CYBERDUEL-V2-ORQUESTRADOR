from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum

class SessionStatus(Enum):
    """Status da sessão"""
    PENDING = "pending"
    PROVISIONING = "provisioning"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class Competitor:
    """Representa um competidor (EDR) na arena"""
    name: str
    edr_id: str
    host_ip: Optional[str] = None
    vm_id: Optional[str] = None
    hp: int = 100
    pontos_defesa: int = 0
    deployment_variables: Dict = field(default_factory=dict)
    
    def tomar_dano(self, dano: int):
        """Aplica dano ao competidor"""
        self.hp -= dano
        if self.hp < 0:
            self.hp = 0
    
    def adicionar_pontos(self, pontos: int):
        """Adiciona pontos de defesa"""
        self.pontos_defesa += pontos
    
    def is_ko(self) -> bool:
        """Verifica se está nocauteado"""
        return self.hp <= 0
    
    def to_dict(self) -> dict:
        """Converte para dicionário"""
        return {
            'name': self.name,
            'edr_id': self.edr_id,
            'host_ip': self.host_ip,
            'vm_id': self.vm_id,
            'hp': self.hp,
            'pontos_defesa': self.pontos_defesa
        }

@dataclass
class SessionResult:
    """Resultado de uma rodada de ataque"""
    atacante: str
    defensor: str
    protocolo: str
    dano_causado: int
    pontos_defesa: int
    tempo_execucao: float
    sucesso: bool
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> dict:
        return {
            'atacante': self.atacante,
            'defensor': self.defensor,
            'protocolo': self.protocolo,
            'dano_causado': self.dano_causado,
            'pontos_defesa': self.pontos_defesa,
            'tempo_execucao': self.tempo_execucao,
            'sucesso': self.sucesso,
            'timestamp': self.timestamp.isoformat()
        }

@dataclass
class BattleSession:
    """Sessão de batalha entre dois EDRs"""
    session_id: str
    mongo_session_id: str  # ID da sessão no MongoDB
    competidor_a: Competitor
    competidor_b: Competitor
    status: SessionStatus = SessionStatus.PENDING
    arena_config: Dict = field(default_factory=dict)
    results: List[SessionResult] = field(default_factory=list)
    error_logs: List[Dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    infrastructure_ready: bool = False
    
    def add_result(self, result: SessionResult):
        """Adiciona resultado de ataque"""
        self.results.append(result)
    
    def add_error(self, severity: str, message: str, stacktrace: str = ""):
        """Adiciona erro aos logs"""
        self.error_logs.append({
            'timestamp': datetime.now().isoformat(),
            'severity': severity,
            'message': message,
            'stacktrace': stacktrace
        })
    
    def get_winner(self) -> Optional[str]:
        """Determina o vencedor"""
        if self.competidor_a.is_ko():
            return self.competidor_b.name
        elif self.competidor_b.is_ko():
            return self.competidor_a.name
        elif self.competidor_a.hp > self.competidor_b.hp:
            return self.competidor_a.name
        elif self.competidor_b.hp > self.competidor_a.hp:
            return self.competidor_b.name
        elif self.competidor_a.pontos_defesa > self.competidor_b.pontos_defesa:
            return f"{self.competidor_a.name} (Por Pontos)"
        elif self.competidor_b.pontos_defesa > self.competidor_a.pontos_defesa:
            return f"{self.competidor_b.name} (Por Pontos)"
        else:
            return "Empate"
    
    def to_dict(self) -> dict:
        """Converte para dicionário"""
        return {
            'session_id': self.session_id,
            'mongo_session_id': self.mongo_session_id,
            'status': self.status.value,
            'competidor_a': self.competidor_a.to_dict(),
            'competidor_b': self.competidor_b.to_dict(),
            'arena_config': self.arena_config,
            'results': [r.to_dict() for r in self.results],
            'error_logs': self.error_logs,
            'created_at': self.created_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'infrastructure_ready': self.infrastructure_ready,
            'winner': self.get_winner() if self.status == SessionStatus.COMPLETED else None
        }