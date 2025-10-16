# Servidor de Câmeras RTSP

Este servidor Python acessa câmeras RTSP e disponibiliza as imagens através de uma API REST para ser consumida por aplicações Next.js.

## Instalação

1. Instale as dependências:

```bash
pip install opencv-python flask flask-cors pillow numpy
```

2. Execute o servidor:

```bash
python index.py
```

O servidor estará disponível em `http://localhost:5000`

## Endpoints da API

### GET /cameras

Lista todas as câmeras disponíveis com seus status

```json
{
  "cameras": [
    {
      "channel": 1,
      "status": "online",
      "stream_url": "/camera/1/stream",
      "snapshot_url": "/camera/1/snapshot"
    }
  ],
  "total": 9
}
```

### GET /camera/{channel}/stream

Stream de vídeo em tempo real da câmera especificada

- Formato: MJPEG stream
- Uso: `<img src="http://localhost:5000/camera/1/stream" />`

### GET /camera/{channel}/snapshot

Snapshot da câmera em formato base64

```json
{
  "channel": 1,
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQ...",
  "status": "online",
  "timestamp": 1697462400.123
}
```

### GET /camera/{channel}/status

Status de uma câmera específica

```json
{
  "channel": 1,
  "status": "online",
  "rtsp_url": "rtsp://admin:Gestaocell1000@gestaocell.ddns-intelbras.com.br:554/cam/realmonitor?channel=1&subtype=1"
}
```

### GET /health

Health check do servidor

```json
{
  "status": "healthy",
  "cameras_online": 5,
  "cameras_total": 9,
  "timestamp": 1697462400.123
}
```

## Uso no Next.js

### Exemplo 1: Exibir stream de vídeo

```jsx
// components/CameraStream.jsx
import { useState, useEffect } from "react";

export default function CameraStream({ channel }) {
  const [isOnline, setIsOnline] = useState(false);

  useEffect(() => {
    // Verificar status da câmera
    fetch(`http://localhost:5000/camera/${channel}/status`)
      .then((res) => res.json())
      .then((data) => setIsOnline(data.status === "online"))
      .catch(console.error);
  }, [channel]);

  if (!isOnline) {
    return <div>Câmera {channel} offline</div>;
  }

  return (
    <div>
      <h3>Câmera {channel}</h3>
      <img
        src={`http://localhost:5000/camera/${channel}/stream`}
        alt={`Câmera ${channel}`}
        style={{ width: "100%", maxWidth: "640px" }}
      />
    </div>
  );
}
```

### Exemplo 2: Exibir snapshot

```jsx
// components/CameraSnapshot.jsx
import { useState, useEffect } from "react";

export default function CameraSnapshot({ channel, refreshInterval = 5000 }) {
  const [snapshot, setSnapshot] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchSnapshot = () => {
      fetch(`http://localhost:5000/camera/${channel}/snapshot`)
        .then((res) => res.json())
        .then((data) => {
          if (data.image) {
            setSnapshot(data.image);
          }
          setLoading(false);
        })
        .catch((err) => {
          console.error(err);
          setLoading(false);
        });
    };

    fetchSnapshot();
    const interval = setInterval(fetchSnapshot, refreshInterval);

    return () => clearInterval(interval);
  }, [channel, refreshInterval]);

  if (loading) {
    return <div>Carregando câmera {channel}...</div>;
  }

  if (!snapshot) {
    return <div>Câmera {channel} indisponível</div>;
  }

  return (
    <div>
      <h3>Câmera {channel}</h3>
      <img
        src={snapshot}
        alt={`Snapshot câmera ${channel}`}
        style={{ width: "100%", maxWidth: "640px" }}
      />
    </div>
  );
}
```

### Exemplo 3: Grid de todas as câmeras

```jsx
// pages/cameras.jsx
import { useState, useEffect } from "react";
import CameraStream from "../components/CameraStream";

export default function CamerasPage() {
  const [cameras, setCameras] = useState([]);

  useEffect(() => {
    fetch("http://localhost:5000/cameras")
      .then((res) => res.json())
      .then((data) => setCameras(data.cameras))
      .catch(console.error);
  }, []);

  return (
    <div>
      <h1>Monitoramento de Câmeras</h1>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
          gap: "20px",
        }}
      >
        {cameras.map((camera) => (
          <CameraStream key={camera.channel} channel={camera.channel} />
        ))}
      </div>
    </div>
  );
}
```

## Configuração CORS para Next.js

Se você estiver executando o Next.js em uma porta diferente (como 3000), certifique-se de que o CORS está configurado corretamente. O servidor já inclui `flask-cors` para permitir requisições cross-origin.

## Características do Servidor

- **Multi-threading**: Cada câmera executa em uma thread separada
- **Reconexão automática**: Tenta reconectar automaticamente em caso de falha
- **Otimização de performance**: Redimensiona imagens e controla qualidade JPEG
- **API RESTful**: Endpoints bem estruturados para integração fácil
- **Status monitoring**: Acompanha o status de cada câmera
- **Health check**: Endpoint para monitoramento da saúde do sistema

## Canais Disponíveis

O servidor está configurado para acessar os canais de 1 a 9:

- Canal 1: `rtsp://admin:Gestaocell1000@gestaocell.ddns-intelbras.com.br:554/cam/realmonitor?channel=1&subtype=1`
- Canal 2: `rtsp://admin:Gestaocell1000@gestaocell.ddns-intelbras.com.br:554/cam/realmonitor?channel=2&subtype=1`
- ...
- Canal 9: `rtsp://admin:Gestaocell1000@gestaocell.ddns-intelbras.com.br:554/cam/realmonitor?channel=9&subtype=1`
