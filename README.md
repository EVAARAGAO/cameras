# API de Câmeras RTSP

API Flask para streaming de câmeras RTSP com suporte a múltiplos canais.

## Endpoints

- `GET /cameras` - Lista todas as câmeras disponíveis
- `GET /camera/<channel>/stream` - Stream de vídeo em tempo real
- `GET /camera/<channel>/snapshot` - Snapshot da câmera em base64
- `GET /camera/<channel>/status` - Status da câmera específica
- `GET /health` - Health check da aplicação

## Configuração

### Variáveis de Ambiente

- `RTSP_BASE_URL`: URL base das câmeras RTSP
- `PORT`: Porta da aplicação (padrão: 5000)

## Deploy

Esta aplicação está configurada para deploy no Railway.app com:
- Gunicorn como servidor WSGI
- OpenCV headless para processamento de vídeo
- CORS configurado para aplicações frontend

## Uso

```javascript
// Listar câmeras
fetch('https://sua-app.railway.app/cameras')

// Stream de vídeo
<img src="https://sua-app.railway.app/camera/1/stream" />

// Snapshot
fetch('https://sua-app.railway.app/camera/1/snapshot')
```