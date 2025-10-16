import cv2
import threading
import time
import os
from flask import Flask, Response, jsonify
from flask_cors import CORS
import io
import base64
from PIL import Image
import numpy as np

app = Flask(__name__)

# Configuração CORS mais específica - adicione seus domínios da Vercel aqui
allowed_origins = [
    "https://log-laur.vercel.app",  # Substitua pelo seu domínio da Vercel
    "http://localhost:3000",  # Para desenvolvimento local
    "http://localhost:3001"   # Para desenvolvimento local alternativo
]

CORS(app, origins=allowed_origins)

# Configurações das câmeras - usando variáveis de ambiente para segurança
RTSP_BASE_URL = os.getenv("RTSP_BASE_URL", "rtsp://admin:Gestaocell1000@gestaocell.ddns-intelbras.com.br:554/cam/realmonitor")
CHANNELS = list(range(1, 10))  # Canais de 1 a 9

# Dicionário para armazenar os frames mais recentes de cada câmera
camera_frames = {}
camera_status = {}

class CameraCapture:
    def __init__(self, channel):
        self.channel = channel
        self.rtsp_url = f"{RTSP_BASE_URL}?channel={channel}&subtype=1"
        self.cap = None
        self.frame = None
        self.running = False
        
    def start(self):
        """Inicia a captura da câmera"""
        self.running = True
        self.cap = cv2.VideoCapture(self.rtsp_url)
        
        # Configurações para melhorar a performance
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.cap.set(cv2.CAP_PROP_FPS, 10)
        
        threading.Thread(target=self._capture_frames, daemon=True).start()
        
    def _capture_frames(self):
        """Captura frames continuamente"""
        retry_count = 0
        max_retries = 5
        
        while self.running:
            try:
                if not self.cap.isOpened():
                    print(f"Tentando reconectar câmera {self.channel}...")
                    self.cap = cv2.VideoCapture(self.rtsp_url)
                    time.sleep(2)
                    continue
                
                ret, frame = self.cap.read()
                
                if ret:
                    self.frame = frame
                    camera_status[self.channel] = "online"
                    retry_count = 0
                else:
                    print(f"Erro ao capturar frame da câmera {self.channel}")
                    camera_status[self.channel] = "offline"
                    retry_count += 1
                    
                    if retry_count >= max_retries:
                        print(f"Máximo de tentativas atingido para câmera {self.channel}")
                        time.sleep(10)  # Aguarda antes de tentar novamente
                        retry_count = 0
                    
                time.sleep(0.1)  # Controla a taxa de frames
                
            except Exception as e:
                print(f"Erro na câmera {self.channel}: {e}")
                camera_status[self.channel] = "error"
                time.sleep(5)
                
    def get_frame(self):
        """Retorna o frame mais recente"""
        return self.frame
        
    def stop(self):
        """Para a captura"""
        self.running = False
        if self.cap:
            self.cap.release()

# Inicializar todas as câmeras
cameras = {}
for channel in CHANNELS:
    camera = CameraCapture(channel)
    cameras[channel] = camera
    camera.start()
    camera_status[channel] = "initializing"

def frame_to_jpeg(frame):
    """Converte frame OpenCV para JPEG"""
    if frame is None:
        return None
    
    # Redimensiona a imagem para economizar largura de banda
    height, width = frame.shape[:2]
    if width > 640:
        new_width = 640
        new_height = int(height * (new_width / width))
        frame = cv2.resize(frame, (new_width, new_height))
    
    # Codifica para JPEG
    ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if ret:
        return buffer.tobytes()
    return None

@app.route('/')
def index():
    """Página inicial com informações da API"""
    return {
        "message": "Servidor de Câmeras RTSP",
        "endpoints": {
            "/cameras": "Lista todas as câmeras disponíveis",
            "/camera/<channel>/stream": "Stream de vídeo da câmera",
            "/camera/<channel>/snapshot": "Snapshot da câmera em base64",
            "/camera/<channel>/status": "Status da câmera"
        },
        "channels": CHANNELS
    }

@app.route('/cameras')
def list_cameras():
    """Lista todas as câmeras e seus status"""
    cameras_info = []
    for channel in CHANNELS:
        cameras_info.append({
            "channel": channel,
            "status": camera_status.get(channel, "unknown"),
            "stream_url": f"/camera/{channel}/stream",
            "snapshot_url": f"/camera/{channel}/snapshot"
        })
    
    return jsonify({
        "cameras": cameras_info,
        "total": len(CHANNELS)
    })

@app.route('/camera/<int:channel>/stream')
def camera_stream(channel):
    """Stream de vídeo da câmera"""
    if channel not in CHANNELS:
        return jsonify({"error": "Canal não encontrado"}), 404
    
    def generate():
        while True:
            camera = cameras.get(channel)
            if camera:
                frame = camera.get_frame()
                if frame is not None:
                    jpeg_frame = frame_to_jpeg(frame)
                    if jpeg_frame:
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + jpeg_frame + b'\r\n')
            time.sleep(0.1)
    
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/camera/<int:channel>/snapshot')
def camera_snapshot(channel):
    """Retorna um snapshot da câmera em base64"""
    if channel not in CHANNELS:
        return jsonify({"error": "Canal não encontrado"}), 404
    
    camera = cameras.get(channel)
    if not camera:
        return jsonify({"error": "Câmera não inicializada"}), 500
    
    frame = camera.get_frame()
    if frame is None:
        return jsonify({
            "error": "Nenhum frame disponível",
            "status": camera_status.get(channel, "unknown")
        }), 503
    
    jpeg_frame = frame_to_jpeg(frame)
    if jpeg_frame:
        # Converte para base64
        base64_image = base64.b64encode(jpeg_frame).decode('utf-8')
        return jsonify({
            "channel": channel,
            "image": f"data:image/jpeg;base64,{base64_image}",
            "status": camera_status.get(channel, "unknown"),
            "timestamp": time.time()
        })
    
    return jsonify({"error": "Erro ao processar imagem"}), 500

@app.route('/camera/<int:channel>/status')
def camera_status_endpoint(channel):
    """Retorna o status de uma câmera específica"""
    if channel not in CHANNELS:
        return jsonify({"error": "Canal não encontrado"}), 404
    
    return jsonify({
        "channel": channel,
        "status": camera_status.get(channel, "unknown"),
        "rtsp_url": f"{RTSP_BASE_URL}?channel={channel}&subtype=1"
    })

@app.route('/health')
def health_check():
    """Endpoint de health check"""
    online_cameras = sum(1 for status in camera_status.values() if status == "online")
    total_cameras = len(CHANNELS)
    
    return jsonify({
        "status": "healthy" if online_cameras > 0 else "degraded",
        "cameras_online": online_cameras,
        "cameras_total": total_cameras,
        "timestamp": time.time()
    })

if __name__ == '__main__':
    try:
        port = int(os.getenv('PORT', 5000))
        print("Iniciando servidor de câmeras...")
        print(f"Canais disponíveis: {CHANNELS}")
        print(f"Servidor rodando na porta {port}")
        print("\nEndpoints disponíveis:")
        print("- GET /cameras - Lista todas as câmeras")
        print("- GET /camera/<channel>/stream - Stream de vídeo")
        print("- GET /camera/<channel>/snapshot - Snapshot em base64")
        print("- GET /camera/<channel>/status - Status da câmera")
        print("- GET /health - Health check")
        
        app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
    except KeyboardInterrupt:
        print("\nParando o servidor...")
        for camera in cameras.values():
            camera.stop()
