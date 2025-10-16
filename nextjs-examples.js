// hooks/useCameras.js
import { useState, useEffect } from "react";

// Hook para listar todas as câmeras
export function useCameras(serverUrl = "http://localhost:5000") {
  const [cameras, setCameras] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${serverUrl}/cameras`)
      .then((res) => res.json())
      .then((data) => {
        setCameras(data.cameras || []);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [serverUrl]);

  return { cameras, loading, error };
}

// Hook para monitorar uma câmera específica
export function useCamera(channel, serverUrl = "http://localhost:5000") {
  const [status, setStatus] = useState("unknown");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const checkStatus = () => {
      fetch(`${serverUrl}/camera/${channel}/status`)
        .then((res) => res.json())
        .then((data) => {
          setStatus(data.status);
          setLoading(false);
          setError(null);
        })
        .catch((err) => {
          setError(err.message);
          setLoading(false);
        });
    };

    checkStatus();
    const interval = setInterval(checkStatus, 10000); // Verifica a cada 10 segundos

    return () => clearInterval(interval);
  }, [channel, serverUrl]);

  return { status, loading, error };
}

// Hook para capturar snapshots
export function useCameraSnapshot(
  channel,
  refreshInterval = 5000,
  serverUrl = "http://localhost:5000"
) {
  const [snapshot, setSnapshot] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdate, setLastUpdate] = useState(null);

  useEffect(() => {
    const fetchSnapshot = () => {
      fetch(`${serverUrl}/camera/${channel}/snapshot`)
        .then((res) => res.json())
        .then((data) => {
          if (data.image) {
            setSnapshot(data.image);
            setLastUpdate(new Date(data.timestamp * 1000));
            setError(null);
          } else {
            setError(data.error || "Erro desconhecido");
          }
          setLoading(false);
        })
        .catch((err) => {
          setError(err.message);
          setLoading(false);
        });
    };

    fetchSnapshot();
    const interval = setInterval(fetchSnapshot, refreshInterval);

    return () => clearInterval(interval);
  }, [channel, refreshInterval, serverUrl]);

  return { snapshot, loading, error, lastUpdate };
}

// Hook para health check do servidor
export function useServerHealth(
  serverUrl = "http://localhost:5000",
  checkInterval = 30000
) {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const checkHealth = () => {
      fetch(`${serverUrl}/health`)
        .then((res) => res.json())
        .then((data) => {
          setHealth(data);
          setLoading(false);
        })
        .catch((err) => {
          setHealth({ status: "error", error: err.message });
          setLoading(false);
        });
    };

    checkHealth();
    const interval = setInterval(checkHealth, checkInterval);

    return () => clearInterval(interval);
  }, [serverUrl, checkInterval]);

  return { health, loading };
}
