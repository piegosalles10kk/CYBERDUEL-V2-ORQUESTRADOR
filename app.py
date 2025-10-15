from flask import Flask
from flask_cors import CORS
import logging
from config import Config
from api import sessions_bp, health_bp

def create_app(config_class=Config):
    """Factory pattern para criar a aplicação Flask"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # CORS
    CORS(app, origins=app.config['ALLOWED_ORIGINS'])
    
    # Logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )
    
    # Registrar Blueprints
    app.register_blueprint(health_bp, url_prefix='/api')
    app.register_blueprint(sessions_bp, url_prefix='/api/sessions')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return {'success': False, 'error': 'Route not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return {'success': False, 'error': 'Internal server error'}, 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=app.config['DEBUG']
    )