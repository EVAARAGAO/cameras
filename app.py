import os
import sys
import logging
from server import app, initialize_cameras

# Configurar logging para produção
if os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RENDER'):
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        stream=sys.stdout
    )

# Inicializar câmeras
print("Inicializando aplicação para produção...")
try:
    initialize_cameras()
    print("Câmeras inicializadas com sucesso!")
except Exception as e:
    print(f"Erro ao inicializar câmeras: {e}")

if __name__ == '__main__':
    # Configurações para diferentes plataformas
    port = int(os.environ.get('PORT', 5000))
    host = os.environ.get('HOST', '0.0.0.0')
    
    print(f"Iniciando servidor em {host}:{port}")
    print(f"Ambiente: {os.environ.get('RAILWAY_ENVIRONMENT', 'local')}")
    
    app.run(
        host=host, 
        port=port, 
        debug=False, 
        threaded=True,
        use_reloader=False  # Importante para produção
    )