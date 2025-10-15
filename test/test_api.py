import pytest
import json
from app import create_app
from config import Config

class TestConfig(Config):
    """Configuração de teste"""
    TESTING = True
    DEBUG = True

@pytest.fixture
def app():
    """Cria instância da aplicação para testes"""
    app = create_app(TestConfig)
    yield app

@pytest.fixture
def client(app):
    """Cliente de teste"""
    return app.test_client()

@pytest.fixture
def runner(app):
    """Runner de comandos CLI"""
    return app.test_cli_runner()


# ============================================
# Health Check Tests
# ============================================

def test_health_check(client):
    """Testa endpoint de health check"""
    response = client.get('/api/health')
    assert response.status_code == 200
    
    data = json.loads(response.data)
    assert data['success'] == True
    assert data['status'] == 'online'
    assert 'timestamp' in data

def test_ping(client):
    """Testa endpoint de ping"""
    response = client.get('/api/ping')
    assert response.status_code == 200
    
    data = json.loads(response.data)
    assert data['message'] == 'pong'


# ============================================
# Session Creation Tests
# ============================================

def test_create_session_success(client):
    """Testa criação de sessão com dados válidos"""
    payload = {
        'mongo_session_id': '507f1f77bcf86cd799439011',
        'edrA': {
            'edr_id': '507f191e810c19729de860ea',
            'name': 'Test EDR A',
            'deployment_variables': {}
        },
        'edrB': {
            'edr_id': '507f191e810c19729de860eb',
            'name': 'Test EDR B',
            'deployment_variables': {}
        },
        'arena_config': {
            'weight_class': 'standard',
            'attack_protocols': ['T1059_PowerShell']
        }
    }
    
    response = client.post(
        '/api/sessions',
        data=json.dumps(payload),
        content_type='application/json'
    )
    
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['success'] == True
    assert 'session_id' in data['data']
    assert data['data']['status'] == 'pending'

def test_create_session_missing_mongo_id(client):
    """Testa criação sem mongo_session_id"""
    payload = {
        'edrA': {'edr_id': 'abc', 'name': 'A'},
        'edrB': {'edr_id': 'def', 'name': 'B'}
    }
    
    response = client.post(
        '/api/sessions',
        data=json.dumps(payload),
        content_type='application/json'
    )
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert data['success'] == False
    assert 'mongo_session_id' in data['error']

def test_create_session_missing_edrs(client):
    """Testa criação sem EDRs"""
    payload = {
        'mongo_session_id': '507f1f77bcf86cd799439011'
    }
    
    response = client.post(
        '/api/sessions',
        data=json.dumps(payload),
        content_type='application/json'
    )
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'edrA' in data['error'] or 'edrB' in data['error']


# ============================================
# Session Retrieval Tests
# ============================================

def test_get_session_not_found(client):
    """Testa busca de sessão inexistente"""
    response = client.get('/api/sessions/nonexistent-id')
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] == False

def test_list_sessions_empty(client):
    """Testa listagem quando não há sessões"""
    response = client.get('/api/sessions')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] == True
    assert data['count'] == 0


# ============================================
# Integration Tests (Mock)
# ============================================

def test_full_session_lifecycle(client, mocker):
    """Testa ciclo completo de uma sessão (mockado)"""
    # Mock Terraform service
    mocker.patch(
        'services.terraform_service.TerraformService.provision',
        return_value=('192.168.1.10', '192.168.1.20')
    )
    
    # Mock WinRM
    mocker.patch(
        'services.attack_service.AttackService._execute_remote_script',
        return_value=True
    )
    
    # Mock callbacks
    mocker.patch('services.callback_service.CallbackService._post')
    
    # 1. Criar sessão
    create_payload = {
        'mongo_session_id': '507f1f77bcf86cd799439011',
        'edrA': {
            'edr_id': '507f191e810c19729de860ea',
            'name': 'EDR Alpha',
            'deployment_variables': {}
        },
        'edrB': {
            'edr_id': '507f191e810c19729de860eb',
            'name': 'EDR Beta',
            'deployment_variables': {}
        },
        'arena_config': {
            'attack_protocols': ['T1059_PowerShell']
        }
    }
    
    response = client.post(
        '/api/sessions',
        data=json.dumps(create_payload),
        content_type='application/json'
    )
    
    assert response.status_code == 201
    session_data = json.loads(response.data)['data']
    session_id = session_data['session_id']
    
    # 2. Provisionar (mockado)
    response = client.post(f'/api/sessions/{session_id}/provision')
    assert response.status_code == 202
    
    # 3. Iniciar (mockado)
    response = client.post(f'/api/sessions/{session_id}/start')
    assert response.status_code == 202
    
    # 4. Parar
    response = client.post(f'/api/sessions/{session_id}/stop')
    assert response.status_code == 200
    
    # 5. Deletar
    response = client.delete(f'/api/sessions/{session_id}')
    assert response.status_code == 200


# ============================================
# Error Handling Tests
# ============================================

def test_404_route(client):
    """Testa rota inexistente"""
    response = client.get('/api/nonexistent')
    assert response.status_code == 404

def test_invalid_json(client):
    """Testa JSON inválido"""
    response = client.post(
        '/api/sessions',
        data='invalid json',
        content_type='application/json'
    )
    assert response.status_code in [400, 500]


# ============================================
# Run tests
# ============================================

if __name__ == '__main__':
    pytest.main([__file__, '-v'])