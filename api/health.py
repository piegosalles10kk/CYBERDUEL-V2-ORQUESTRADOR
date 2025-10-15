from flask import Blueprint, jsonify
from datetime import datetime

health_bp = Blueprint('health', __name__)

@health_bp.route('/health', methods=['GET'])
def health_check():
    """
    GET /api/health
    Verifica se a API está online
    """
    return jsonify({
        'success': True,
        'service': 'CyberDuel Orchestrator',
        'status': 'online',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    }), 200

@health_bp.route('/ping', methods=['GET'])
def ping():
    """
    GET /api/ping
    Ping simples
    """
    return jsonify({
        'success': True,
        'message': 'pong'
    }), 200