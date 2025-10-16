# Guia de Deployment

## Servidor Python

### Desenvolvimento Local

1. Execute `start_server.bat` ou:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python server.py
```

### Produção com Docker

Crie um `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependências do sistema para OpenCV
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgtk-3-0 \
    libavcodec-dev \
    libavformat-dev \
    libswscale-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["python", "server.py"]
```

### Produção com Gunicorn

```bash
pip install gunicorn
gunicorn --bind 0.0.0.0:5000 --workers 4 --timeout 120 server:app
```

### Variáveis de Ambiente

Crie um arquivo `.env`:

```
RTSP_USERNAME=admin
RTSP_PASSWORD=Gestaocell1000
RTSP_HOST=gestaocell.ddns-intelbras.com.br
RTSP_PORT=554
SERVER_HOST=0.0.0.0
SERVER_PORT=5000
```

## Next.js

### Instalação das Dependências

```bash
npm install
# ou
yarn install
```

### Configuração do Next.js

Crie `next.config.js`:

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: {
    domains: ["localhost"], // Adicione seu domínio do servidor
    dangerouslyAllowSVG: true,
  },
  async rewrites() {
    return [
      {
        source: "/api/cameras/:path*",
        destination: "http://localhost:5000/:path*", // Proxy para o servidor Python
      },
    ];
  },
};

module.exports = nextConfig;
```

### Variáveis de Ambiente (.env.local)

```
NEXT_PUBLIC_CAMERA_SERVER_URL=http://localhost:5000
CAMERA_SERVER_URL=http://localhost:5000
```

### Deployment em Produção

#### Vercel

1. Configure as variáveis de ambiente no painel da Vercel
2. O servidor Python deve estar em um servidor separado
3. Configure CORS adequadamente

#### Docker

```dockerfile
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
```

## Nginx (Opcional)

Para servir o servidor Python através do Nginx:

```nginx
server {
    listen 80;
    server_name seu-dominio.com;

    location / {
        proxy_pass http://localhost:3000;  # Next.js
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /api/cameras/ {
        proxy_pass http://localhost:5000/;  # Servidor Python
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_buffering off;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
}
```

## Segurança

### Autenticação

Adicione autenticação ao servidor Python:

```python
from functools import wraps
from flask import request, jsonify

def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth = request.headers.get('Authorization')
        if not auth or not validate_token(auth):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/cameras')
@require_auth
def list_cameras():
    # ...
```

### HTTPS

Use certificados SSL em produção:

```python
if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        ssl_context=('cert.pem', 'key.pem')  # Certificados SSL
    )
```

## Monitoramento

### Logs

Configure logging adequado:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('camera_server.log'),
        logging.StreamHandler()
    ]
)
```

### Health Checks

Use o endpoint `/health` para monitoramento:

```bash
curl http://localhost:5000/health
```

## Performance

### Otimizações do Servidor Python

- Use Redis para cache de frames
- Implemente rate limiting
- Configure connection pooling
- Use WebSocket para updates em tempo real

### Otimizações do Next.js

- Implement Image optimization
- Use SWR ou React Query para cache
- Lazy loading de componentes
- Code splitting

## Troubleshooting

### Problemas Comuns

1. **Câmeras não conectam**

   - Verifique conectividade de rede
   - Teste URLs RTSP manualmente
   - Verifique credenciais

2. **High CPU Usage**

   - Reduza FPS nas configurações
   - Diminua resolução das imagens
   - Limite número de câmeras simultâneas

3. **Memory Leaks**

   - Monitore uso de memória
   - Implemente garbage collection manual
   - Reinicie processo periodicamente

4. **CORS Issues**
   - Configure CORS adequadamente
   - Use proxy no Next.js se necessário
