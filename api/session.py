from flask import Blueprint, request, jsonify
import logging
from services.orchestrator_service import OrchestratorService

sessions_bp = Blueprint('sessions', __name__)
logger = logging.getLogger(__name__)

# Instância única do serviço de orquestração
orchestrator = OrchestratorService()

@sessions_bp.route('', methods=['POST'])
def create_session():
    """
    POST /api/sessions
    
    Body:
    {
      "mongo_session_id": "507f1f77bcf86cd799439011",
      "edrA": {
        "edr_id": "507f191e810c19729de860ea",
        "name": "CrowdStrike Falcon",
        "deployment_variables": {...}
      },
      "edrB": {
        "edr_id": "507f191e810c19729de860eb",
        "name": "Microsoft Defender",
        "deployment_variables": {...}
      },
      "arena_config": {
        "weight_class": "standard",
        "attack_protocols": ["T1059_PowerShell", "T1027_Obfuscation"],
        "simultaneous_attacks": true
      }
    }
    """
    try:
        data = request.get_json()
        
        # Validação básica
        if not data.get('mongo_session_id'):
            return jsonify({
                'success': False,
                'error': 'mongo_session_id is required'
            }), 400
        
        if not data.get('edrA') or not data.get('edrB'):
            return jsonify({
                'success': False,
                'error': 'Both edrA and edrB are required'
            }), 400
        
        # Criar sessão
        session = orchestrator.create_session(
            mongo_session_id=data['mongo_session_id'],
            edr_a_data=data['edrA'],
            edr_b_data=data['edrB'],
            arena_config=data.get('arena_config', {})
        )
        
        logger.info(f"✅ Session created: {session.session_id}")
        
        return jsonify({
            'success': True,
            'data': session.to_dict()
        }), 201
        
    except Exception as e:
        logger.error(f"❌ Error creating session: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('/<session_id>', methods=['GET'])
def get_session(session_id):
    """
    GET /api/sessions/{session_id}
    Retorna o estado atual da sessão
    """
    try:
        session = orchestrator.get_session(session_id)
        
        if not session:
            return jsonify({
                'success': False,
                'error': 'Session not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': session.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Error getting session: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('/<session_id>/provision', methods=['POST'])
def provision_infrastructure(session_id):
    """
    POST /api/sessions/{session_id}/provision
    Provisiona a infraestrutura (VMs) para a sessão
    """
    try:
        session = orchestrator.get_session(session_id)
        
        if not session:
            return jsonify({
                'success': False,
                'error': 'Session not found'
            }), 404
        
        # Provisionar de forma assíncrona
        orchestrator.provision_infrastructure(session_id)
        
        return jsonify({
            'success': True,
            'message': 'Infrastructure provisioning started',
            'session_id': session_id
        }), 202
        
    except Exception as e:
        logger.error(f"❌ Error provisioning infrastructure: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('/<session_id>/start', methods=['POST'])
def start_battle(session_id):
    """
    POST /api/sessions/{session_id}/start
    Inicia os ataques da batalha
    """
    try:
        session = orchestrator.get_session(session_id)
        
        if not session:
            return jsonify({
                'success': False,
                'error': 'Session not found'
            }), 404
        
        if not session.infrastructure_ready:
            return jsonify({
                'success': False,
                'error': 'Infrastructure not ready'
            }), 400
        
        # Iniciar batalha de forma assíncrona
        orchestrator.start_battle(session_id)
        
        return jsonify({
            'success': True,
            'message': 'Battle started',
            'session_id': session_id
        }), 202
        
    except Exception as e:
        logger.error(f"❌ Error starting battle: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('/<session_id>/pause', methods=['POST'])
def pause_battle(session_id):
    """
    POST /api/sessions/{session_id}/pause
    Pausa a batalha
    """
    try:
        orchestrator.pause_battle(session_id)
        
        return jsonify({
            'success': True,
            'message': 'Battle paused'
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Error pausing battle: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('/<session_id>/stop', methods=['POST'])
def stop_battle(session_id):
    """
    POST /api/sessions/{session_id}/stop
    Para a batalha
    """
    try:
        orchestrator.stop_battle(session_id)
        
        return jsonify({
            'success': True,
            'message': 'Battle stopped'
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Error stopping battle: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('/<session_id>', methods=['DELETE'])
def delete_session(session_id):
    """
    DELETE /api/sessions/{session_id}
    Remove a sessão e libera recursos
    """
    try:
        orchestrator.delete_session(session_id)
        
        return jsonify({
            'success': True,
            'message': 'Session deleted'
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Error deleting session: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('', methods=['GET'])
def list_sessions():
    """
    GET /api/sessions
    Lista todas as sessões ativas
    """
    try:
        sessions = orchestrator.list_sessions()
        
        return jsonify({
            'success': True,
            'data': [s.to_dict() for s in sessions],
            'count': len(sessions)
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Error listing sessions: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@sessions_bp.route('/<session_id>/results', methods=['GET'])
def get_results(session_id):
    """
    GET /api/sessions/{session_id}/results
    Retorna os resultados da batalha em tempo real
    """
    try:
        session = orchestrator.get_session(session_id)
        
        if not session:
            return jsonify({
                'success': False,
                'error': 'Session not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': {
                'results': [r.to_dict() for r in session.results],
                'competidor_a': session.competidor_a.to_dict(),
                'competidor_b': session.competidor_b.to_dict(),
                'winner': session.get_winner() if session.status.value == 'completed' else None
            }
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Error getting results: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500