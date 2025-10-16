# Hospedagem Gratuita na Internet - Guia Completo

## 🚀 Opções de Hospedagem Gratuita

### 1. **Railway.app** (Recomendado para este projeto)

- ✅ Suporte nativo ao Python
- ✅ Permite streaming de vídeo
- ✅ Fácil deploy com GitHub
- ✅ 500 horas grátis por mês
- ✅ Suporte a WebSockets

**Como fazer deploy:**

1. Crie uma conta em https://railway.app
2. Conecte seu repositório GitHub
3. Railway detectará automaticamente o Python
4. Configure as variáveis de ambiente

### 2. **Render.com**

- ✅ Plano gratuito generoso
- ✅ Suporte a Python
- ✅ SSL automático
- ❌ Hiberna após 15min de inatividade
- ❌ Pode ter limitações com streaming

### 3. **Fly.io**

- ✅ Excelente para aplicações Python
- ✅ Boa performance
- ✅ Suporte a streaming
- ❌ Configuração mais complexa

### 4. **Heroku** (Limitado)

- ❌ Plano gratuito foi descontinuado
- ❌ Apenas planos pagos

## 🎯 Preparação do Projeto para Deploy

### Passo 1: Modificar server.py para produção

Crie um arquivo `app.py` otimizado para produção:

```python
import os
from server import app, initialize_cameras

# Configurações para produção
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    host = os.environ.get('HOST', '0.0.0.0')

    # Inicializa as câmeras
    initialize_cameras()

    app.run(host=host, port=port, debug=False, threaded=True)
```

### Passo 2: Criar Procfile (para Railway/Render)

```
web: python app.py
```

### Passo 3: Atualizar requirements.txt

```txt
opencv-python-headless==4.8.1.78
flask==3.0.0
flask-cors==4.0.0
pillow==10.0.1
numpy==1.24.3
gunicorn==21.2.0
```

### Passo 4: Configurar variáveis de ambiente

```bash
PORT=5000
HOST=0.0.0.0
RTSP_USERNAME=admin
RTSP_PASSWORD=Gestaocell1000
RTSP_HOST=gestaocell.ddns-intelbras.com.br
```

## 🔧 Deploy no Railway (Método Recomendado)

### 1. Preparar o repositório

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/seuusuario/camera-server.git
git push -u origin main
```

### 2. Deploy automático

1. Acesse https://railway.app
2. Clique em "Start a New Project"
3. Selecione "Deploy from GitHub repo"
4. Escolha seu repositório
5. Railway detectará Python automaticamente

### 3. Configurar domínio

1. Vá em Settings > Networking
2. Clique em "Generate Domain"
3. Sua aplicação estará em: `https://seuapp.railway.app`

## 🐳 Deploy no Render.com

### 1. Criar render.yaml

```yaml
services:
  - type: web
    name: camera-server
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python app.py
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.0
```

### 2. Deploy automático

1. Acesse https://render.com
2. Conecte com GitHub
3. Selecione o repositório
4. Render detectará as configurações

## ☁️ Deploy no Fly.io

### 1. Instalar Fly CLI

```bash
# Windows (PowerShell)
iwr https://fly.io/install.ps1 -useb | iex

# Verificar instalação
fly version
```

### 2. Criar Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgtk-3-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

CMD ["python", "app.py"]
```

### 3. Configurar fly.toml

```toml
app = "camera-server-app"
primary_region = "gru"

[build]

[http_service]
  internal_port = 8080
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true

[[vm]]
  cpu_kind = "shared"
  cpus = 1
  memory_mb = 512
```

### 4. Deploy

```bash
fly auth login
fly launch
fly deploy
```

## 🔒 Configurações de Segurança

### Adicionar autenticação básica

```python
from functools import wraps
from flask import request, jsonify
import os

def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_token = request.headers.get('Authorization')
        expected_token = os.environ.get('API_TOKEN', 'default-token')

        if not auth_token or auth_token != f'Bearer {expected_token}':
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

# Aplicar em endpoints sensíveis
@app.route('/cameras')
@require_auth
def list_cameras():
    # ...
```

### Rate Limiting

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["100 per hour"]
)

@app.route('/camera/<int:channel>/stream')
@limiter.limit("10 per minute")
def camera_stream(channel):
    # ...
```

## 📱 Configuração do Next.js para Produção

### Atualizar URLs no Next.js

```javascript
// next.config.js
const nextConfig = {
  env: {
    NEXT_PUBLIC_CAMERA_SERVER_URL:
      process.env.NODE_ENV === "production"
        ? "https://seuapp.railway.app"
        : "http://localhost:5000",
  },
  async rewrites() {
    return [
      {
        source: "/api/cameras/:path*",
        destination:
          process.env.NODE_ENV === "production"
            ? "https://seuapp.railway.app/:path*"
            : "http://localhost:5000/:path*",
      },
    ];
  },
};
```

### Hooks atualizados

```javascript
// hooks/useCameras.js
const getServerUrl = () => {
  return process.env.NEXT_PUBLIC_CAMERA_SERVER_URL || "http://localhost:5000";
};

export function useCameras() {
  const [cameras, setCameras] = useState([]);
  const serverUrl = getServerUrl();

  // ... resto do código
}
```

## 🔍 Monitoramento e Logs

### Configurar logging para produção

```python
import logging
import sys

if os.environ.get('ENVIRONMENT') == 'production':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        stream=sys.stdout
    )
```

### Health check endpoint

```python
@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': time.time(),
        'version': '2.0'
    })
```

## 🚨 Limitações dos Planos Gratuitos

### Railway

- 500 horas/mês
- 1GB RAM
- 1 CPU compartilhado
- 1GB storage

### Render

- 750 horas/mês
- 512MB RAM
- Hiberna após 15min
- Builds lentos

### Fly.io

- 3 VMs pequenas gratuitas
- 160GB bandwidth/mês
- 3GB storage

## 🎯 Próximos Passos

1. **Escolha a plataforma** (recomendo Railway para este projeto)
2. **Prepare o código** com as modificações acima
3. **Configure o repositório Git**
4. **Faça o deploy**
5. **Teste a URL pública**
6. **Atualize o Next.js** com a nova URL

## ⚠️ Considerações Importantes

- **Streaming de vídeo** consome bastante largura de banda
- **Planos gratuitos têm limitações** de CPU e memória
- **Câmeras RTSP** podem ter problemas de conectividade através de proxies
- **Considere usar WebSockets** para melhor performance
- **Monitore o uso** para não exceder limites gratuitos

Para projetos em produção real, considere planos pagos ou VPS dedicados.
