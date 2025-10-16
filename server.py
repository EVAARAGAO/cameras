import cv2
import threading
import time
import json
import os
from flask import Flask, Response, jsonify
from flask_cors import CORS
import io
import base64
from PIL import Image
import numpy as np

# Carrega configurações
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            return json.load(f)
    return {}

config = load_config()

app = Flask(__name__)
CORS(app)  # Permite requisições do Next.js

# Configurações das câmeras
RTSP_CONFIG = config.get('rtsp', {})
SERVER_CONFIG = config.get('server', {})
CAMERA_CONFIG = config.get('cameras', {})
IMAGE_CONFIG = config.get('image', {})

RTSP_BASE_URL = RTSP_CONFIG.get('base_url', "rtsp://admin:Gestaocell1000@gestaocell.ddns-intelbras.com.br:554/cam/realmonitor")
CHANNELS = CAMERA_CONFIG.get('channels', list(range(1, 10)))
MAX_RETRIES = CAMERA_CONFIG.get('max_retries', 5)
RETRY_DELAY = CAMERA_CONFIG.get('retry_delay', 10)
FRAME_RATE = CAMERA_CONFIG.get('frame_rate', 10)
BUFFER_SIZE = CAMERA_CONFIG.get('buffer_size', 1)
MAX_WIDTH = IMAGE_CONFIG.get('max_width', 640)
JPEG_QUALITY = IMAGE_CONFIG.get('jpeg_quality', 80)

# Dicionário para armazenar os frames mais recentes de cada câmera
camera_frames = {}
camera_status = {}
camera_stats = {}

class CameraCapture:
    def __init__(self, channel):
        self.channel = channel
        self.rtsp_url = f"{RTSP_BASE_URL}?channel={channel}&subtype={RTSP_CONFIG.get('subtype', 1)}"
        self.cap = None
        self.frame = None
        self.running = False
        self.last_frame_time = None
        self.frame_count = 0
        self.error_count = 0
        
    def start(self):
        """Inicia a captura da câmera"""
        self.running = True
        self.cap = cv2.VideoCapture(self.rtsp_url)
        
        # Configurações para melhorar a performance
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, BUFFER_SIZE)
        self.cap.set(cv2.CAP_PROP_FPS, FRAME_RATE)
        
        # Timeout para conexão
        self.cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)
        self.cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000)
        
        camera_stats[self.channel] = {
            'start_time': time.time(),
            'frame_count': 0,
            'error_count': 0,
            'last_frame_time': None,
            'fps': 0
        }
        
        threading.Thread(target=self._capture_frames, daemon=True).start()
        
    def _capture_frames(self):
        """Captura frames continuamente"""
        retry_count = 0
        last_fps_time = time.time()
        fps_frame_count = 0
        
        while self.running:
            try:
                if not self.cap.isOpened():
                    print(f"Tentando reconectar câmera {self.channel}...")
                    self.cap = cv2.VideoCapture(self.rtsp_url)
                    self.cap.set(cv2.CAP_PROP_BUFFERSIZE, BUFFER_SIZE)
                    self.cap.set(cv2.CAP_PROP_FPS, FRAME_RATE)
                    self.cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)
                    self.cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000)
                    time.sleep(2)
                    continue
                
                ret, frame = self.cap.read()
                
                if ret:
                    self.frame = frame
                    self.last_frame_time = time.time()
                    self.frame_count += 1
                    fps_frame_count += 1
                    
                    camera_status[self.channel] = "online"
                    retry_count = 0
                    
                    # Calcula FPS
                    current_time = time.time()
                    if current_time - last_fps_time >= 1.0:
                        fps = fps_frame_count / (current_time - last_fps_time)
                        camera_stats[self.channel].update({
                            'frame_count': self.frame_count,
                            'last_frame_time': self.last_frame_time,
                            'fps': round(fps, 2)
                        })
                        fps_frame_count = 0
                        last_fps_time = current_time
                        
                else:
                    print(f"Erro ao capturar frame da câmera {self.channel}")
                    camera_status[self.channel] = "offline"
                    retry_count += 1
                    self.error_count += 1
                    camera_stats[self.channel]['error_count'] = self.error_count
                    
                    if retry_count >= MAX_RETRIES:
                        print(f"Máximo de tentativas atingido para câmera {self.channel}")
                        time.sleep(RETRY_DELAY)
                        retry_count = 0
                    
                time.sleep(1.0 / FRAME_RATE)  # Controla a taxa de frames
                
            except Exception as e:
                print(f"Erro na câmera {self.channel}: {e}")
                camera_status[self.channel] = "error"
                self.error_count += 1
                if self.channel in camera_stats:
                    camera_stats[self.channel]['error_count'] = self.error_count
                time.sleep(5)
                
    def get_frame(self):
        """Retorna o frame mais recente"""
        return self.frame
        
    def get_stats(self):
        """Retorna estatísticas da câmera"""
        return camera_stats.get(self.channel, {})
        
    def stop(self):
        """Para a captura"""
        self.running = False
        if self.cap:
            self.cap.release()

# Inicializar todas as câmeras
cameras = {}

def initialize_cameras():
    """Inicializa todas as câmeras"""
    for channel in CHANNELS:
        camera = CameraCapture(channel)
        cameras[channel] = camera
        camera.start()
        camera_status[channel] = "initializing"
        print(f"Iniciando câmera {channel}...")

def frame_to_jpeg(frame):
    """Converte frame OpenCV para JPEG"""
    if frame is None:
        return None
    
    # Redimensiona a imagem para economizar largura de banda
    height, width = frame.shape[:2]
    if width > MAX_WIDTH:
        new_width = MAX_WIDTH
        new_height = int(height * (new_width / width))
        frame = cv2.resize(frame, (new_width, new_height))
    
    # Codifica para JPEG
    ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    if ret:
        return buffer.tobytes()
    return None

@app.route('/')
def index():
    """Página inicial com informações da API"""
    return {
        "message": "Servidor de Câmeras RTSP",
        "version": "2.0",
        "endpoints": {
            "/cameras": "Lista todas as câmeras disponíveis",
            "/camera/<channel>/stream": "Stream de vídeo da câmera",
            "/camera/<channel>/snapshot": "Snapshot da câmera em base64",
            "/camera/<channel>/status": "Status da câmera",
            "/camera/<channel>/stats": "Estatísticas da câmera",
            "/config": "Configuração atual do servidor",
            "/health": "Health check do servidor"
        },
        "channels": CHANNELS,
        "config": {
            "max_width": MAX_WIDTH,
            "jpeg_quality": JPEG_QUALITY,
            "frame_rate": FRAME_RATE
        }
    }

@app.route('/config')
def get_config():
    """Retorna a configuração atual"""
    return jsonify({
        "rtsp": {
            "base_url": RTSP_BASE_URL,
            "host": RTSP_CONFIG.get('host'),
            "port": RTSP_CONFIG.get('port'),
            "subtype": RTSP_CONFIG.get('subtype')
        },
        "server": SERVER_CONFIG,
        "cameras": CAMERA_CONFIG,
        "image": IMAGE_CONFIG
    })

@app.route('/cameras')
def list_cameras():
    """Lista todas as câmeras e seus status"""
    cameras_info = []
    for channel in CHANNELS:
        camera_info = {
            "channel": channel,
            "status": camera_status.get(channel, "unknown"),
            "stream_url": f"/camera/{channel}/stream",
            "snapshot_url": f"/camera/{channel}/snapshot",
            "stats_url": f"/camera/{channel}/stats"
        }
        
        # Adiciona estatísticas básicas
        stats = camera_stats.get(channel, {})
        if stats:
            camera_info.update({
                "fps": stats.get('fps', 0),
                "frame_count": stats.get('frame_count', 0),
                "error_count": stats.get('error_count', 0)
            })
        
        cameras_info.append(camera_info)
    
    return jsonify({
        "cameras": cameras_info,
        "total": len(CHANNELS),
        "online": sum(1 for status in camera_status.values() if status == "online"),
        "offline": sum(1 for status in camera_status.values() if status == "offline")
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
            "timestamp": time.time(),
            "size": len(jpeg_frame)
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
        "rtsp_url": f"{RTSP_BASE_URL}?channel={channel}&subtype={RTSP_CONFIG.get('subtype', 1)}"
    })

@app.route('/camera/<int:channel>/stats')
def camera_stats_endpoint(channel):
    """Retorna estatísticas detalhadas de uma câmera"""
    if channel not in CHANNELS:
        return jsonify({"error": "Canal não encontrado"}), 404
    
    camera = cameras.get(channel)
    if not camera:
        return jsonify({"error": "Câmera não inicializada"}), 500
    
    stats = camera.get_stats()
    status = camera_status.get(channel, "unknown")
    
    result = {
        "channel": channel,
        "status": status,
        "stats": stats
    }
    
    if stats.get('start_time'):
        result["uptime"] = time.time() - stats['start_time']
    
    return jsonify(result)

@app.route('/health')
def health_check():
    """Endpoint de health check"""
    online_cameras = sum(1 for status in camera_status.values() if status == "online")
    total_cameras = len(CHANNELS)
    
    return jsonify({
        "status": "healthy" if online_cameras > 0 else "degraded",
        "cameras_online": online_cameras,
        "cameras_total": total_cameras,
        "cameras_offline": sum(1 for status in camera_status.values() if status == "offline"),
        "cameras_error": sum(1 for status in camera_status.values() if status == "error"),
        "timestamp": time.time(),
        "uptime": time.time() - start_time if 'start_time' in globals() else 0
    })

if __name__ == '__main__':
    try:
        start_time = time.time()
        
        print("=" * 50)
        print("Servidor de Câmeras RTSP v2.0")
        print("=" * 50)
        print(f"Canais configurados: {CHANNELS}")
        print(f"Qualidade JPEG: {JPEG_QUALITY}%")
        print(f"Largura máxima: {MAX_WIDTH}px")
        print(f"FPS configurado: {FRAME_RATE}")
        print("-" * 50)
        
        # Inicializa as câmeras
        initialize_cameras()
        
        print("Servidor rodando em http://localhost:5000")
        print("\nEndpoints disponíveis:")
        print("- GET /cameras - Lista todas as câmeras")
        print("- GET /camera/<channel>/stream - Stream de vídeo")
        print("- GET /camera/<channel>/snapshot - Snapshot em base64")
        print("- GET /camera/<channel>/status - Status da câmera")
        print("- GET /camera/<channel>/stats - Estatísticas da câmera")
        print("- GET /config - Configuração do servidor")
        print("- GET /health - Health check")
        print("-" * 50)
        print("Pressione Ctrl+C para parar o servidor")
        print("=" * 50)
        
        host = SERVER_CONFIG.get('host', '0.0.0.0')
        port = SERVER_CONFIG.get('port', 5000)
        debug = SERVER_CONFIG.get('debug', False)
        
        app.run(host=host, port=port, debug=debug, threaded=True)
        
    except KeyboardInterrupt:
        print("\n" + "=" * 50)
        print("Parando o servidor...")
        for camera in cameras.values():
            camera.stop()
        print("Servidor parado com sucesso!")
        print("=" * 50)