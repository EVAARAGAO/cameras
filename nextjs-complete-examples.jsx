// Exemplos completos para Next.js
// components/CameraGrid.jsx

import { useState, useEffect } from 'react';
import { useCameras, useCamera, useCameraSnapshot } from '../hooks/useCameras';

// Componente individual da câmera
function CameraCard({ channel, serverUrl = 'http://localhost:5000' }) {
  const { status } = useCamera(channel, serverUrl);
  const { snapshot, loading, error, lastUpdate } = useCameraSnapshot(channel, 3000, serverUrl);

  const getStatusColor = (status) => {
    switch (status) {
      case 'online': return '#10B981'; // verde
      case 'offline': return '#EF4444'; // vermelho
      case 'error': return '#F59E0B'; // amarelo
      default: return '#6B7280'; // cinza
    }
  };

  return (
    <div style={{
      border: '1px solid #e5e5e5',
      borderRadius: '8px',
      padding: '16px',
      background: 'white',
      boxShadow: '0 1px 3px rgba(0, 0, 0, 0.1)'
    }}>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '12px'
      }}>
        <h3 style={{ margin: 0, fontSize: '18px' }}>Câmera {channel}</h3>
        <div style={{
          width: '12px',
          height: '12px',
          borderRadius: '50%',
          backgroundColor: getStatusColor(status)
        }} />
      </div>

      {loading && (
        <div style={{
          height: '240px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: '#f3f4f6',
          borderRadius: '4px'
        }}>
          Carregando...
        </div>
      )}

      {error && (
        <div style={{
          height: '240px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: '#fef2f2',
          borderRadius: '4px',
          color: '#dc2626'
        }}>
          {error}
        </div>
      )}

      {snapshot && !loading && (
        <div>
          <img
            src={snapshot}
            alt={`Câmera ${channel}`}
            style={{
              width: '100%',
              height: 'auto',
              maxHeight: '240px',
              objectFit: 'cover',
              borderRadius: '4px'
            }}
          />
          {lastUpdate && (
            <p style={{
              fontSize: '12px',
              color: '#6b7280',
              margin: '8px 0 0 0'
            }}>
              Última atualização: {lastUpdate.toLocaleTimeString()}
            </p>
          )}
        </div>
      )}

      <div style={{ marginTop: '12px' }}>
        <span style={{
          fontSize: '12px',
          color: '#6b7280',
          textTransform: 'capitalize'
        }}>
          Status: {status}
        </span>
      </div>
    </div>
  );
}

// Componente principal com grid de câmeras
export default function CameraGrid({ serverUrl = 'http://localhost:5000' }) {
  const { cameras, loading, error } = useCameras(serverUrl);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '40px' }}>
        <h2>Carregando câmeras...</h2>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ textAlign: 'center', padding: '40px', color: '#dc2626' }}>
        <h2>Erro ao carregar câmeras</h2>
        <p>{error}</p>
      </div>
    );
  }

  return (
    <div>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '24px'
      }}>
        <h1>Monitoramento de Câmeras</h1>
        <div style={{ fontSize: '14px', color: '#6b7280' }}>
          {cameras.filter(c => c.status === 'online').length} de {cameras.length} câmeras online
        </div>
      </div>

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
        gap: '20px'
      }}>
        {cameras.map(camera => (
          <CameraCard
            key={camera.channel}
            channel={camera.channel}
            serverUrl={serverUrl}
          />
        ))}
      </div>
    </div>
  );
}

// Componente para stream ao vivo
// components/CameraLiveStream.jsx
export function CameraLiveStream({ channel, serverUrl = 'http://localhost:5000' }) {
  const { status } = useCamera(channel, serverUrl);
  const [imageError, setImageError] = useState(false);

  if (status !== 'online') {
    return (
      <div style={{
        height: '480px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#f3f4f6',
        borderRadius: '8px'
      }}>
        <div style={{ textAlign: 'center' }}>
          <h3>Câmera {channel}</h3>
          <p>Status: {status}</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h3>Câmera {channel} - Stream Ao Vivo</h3>
      {imageError ? (
        <div style={{
          height: '480px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: '#fef2f2',
          borderRadius: '8px',
          color: '#dc2626'
        }}>
          Erro ao carregar stream
        </div>
      ) : (
        <img
          src={`${serverUrl}/camera/${channel}/stream`}
          alt={`Stream câmera ${channel}`}
          style={{
            width: '100%',
            height: 'auto',
            maxHeight: '480px',
            objectFit: 'cover',
            borderRadius: '8px'
          }}
          onError={() => setImageError(true)}
          onLoad={() => setImageError(false)}
        />
      )}
    </div>
  );
}

// Página principal - pages/cameras.jsx
import Head from 'next/head';
import CameraGrid from '../components/CameraGrid';
import { useServerHealth } from '../hooks/useCameras';

export default function CamerasPage() {
  const { health } = useServerHealth();

  return (
    <>
      <Head>
        <title>Monitoramento de Câmeras</title>
        <meta name="description" content="Sistema de monitoramento de câmeras RTSP" />
      </Head>

      <div style={{
        minHeight: '100vh',
        backgroundColor: '#f9fafb',
        padding: '20px'
      }}>
        <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
          {/* Header com status do servidor */}
          {health && (
            <div style={{
              backgroundColor: health.status === 'healthy' ? '#dcfce7' : '#fef3c7',
              border: `1px solid ${health.status === 'healthy' ? '#16a34a' : '#d97706'}`,
              borderRadius: '8px',
              padding: '12px 16px',
              marginBottom: '24px'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{
                  color: health.status === 'healthy' ? '#15803d' : '#92400e',
                  fontWeight: '500'
                }}>
                  Servidor: {health.status === 'healthy' ? 'Online' : 'Degradado'}
                </span>
                <span style={{ fontSize: '14px', color: '#6b7280' }}>
                  {health.cameras_online}/{health.cameras_total} câmeras online
                </span>
              </div>
            </div>
          )}

          <CameraGrid />
        </div>
      </div>
    </>
  );
}

// API route para proxy - pages/api/cameras/[...path].js
// Este endpoint pode ser usado se você quiser fazer proxy das requisições pelo Next.js
export default async function handler(req, res) {
  const { path } = req.query;
  const serverUrl = process.env.CAMERA_SERVER_URL || 'http://localhost:5000';
  
  try {
    const apiPath = Array.isArray(path) ? path.join('/') : path;
    const response = await fetch(`${serverUrl}/${apiPath}`);
    const data = await response.json();
    
    res.status(response.status).json(data);
  } catch (error) {
    res.status(500).json({ error: 'Erro ao comunicar com o servidor de câmeras' });
  }
}