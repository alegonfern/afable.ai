import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { authService } from '../services/auth';
import { Signo } from '../components/Signo';
import { useThemeMode } from '../context/ThemeContext';
import './AuthPages.css';

const CLAVE = 'afable-demo';

// La sesión abierta ya es la de una demo que sigue vigente: se vuelve a ella en vez de crear otra.
function demoAbierta() {
  const s = authService.getCurrentUser();
  try {
    return !!s && String(s.user_id) === localStorage.getItem(CLAVE) && s.exp * 1000 > Date.now();
  } catch {
    return false;
  }
}

/* Modo demo (31-12-2026): entra a una empresa ficticia sin preguntar nada. Vive en /demo. */
export default function DemoPage() {
  const { mode } = useThemeMode();
  const [error, setError] = useState('');
  const pedido = useRef(false);

  const entrar = async () => {
    setError('');
    try {
      if (!demoAbierta()) {
        const { data } = await api.entrarDemo();
        authService.login(data.access, data.refresh);
        try { localStorage.setItem(CLAVE, String(authService.getCurrentUser()?.user_id)); } catch { /* sin almacenamiento */ }
      }
      // Recarga completa: no queda nada en memoria de una sesión anterior.
      window.location.replace('/app');
    } catch (e) {
      setError(e.response?.status === 429 ? 'Entró muchas veces seguidas. Intente de nuevo más tarde.'
        : e.response?.data?.detail || 'No se pudo abrir el modo demo.');
    }
  };

  useEffect(() => {
    if (pedido.current) return;
    pedido.current = true;
    entrar();
  }, []);

  return (
    <div className="auth-page">
      <div className="auth-card" aria-live="polite">
        <div className="auth-signo"><Signo size={84} color={mode === 'dark' ? '242,242,242' : '36,36,36'} /></div>
        <h1 className="auth-title">Modo demo</h1>
        <p className="auth-subtitle">{error || 'Preparando una empresa ficticia…'}</p>
        {error && <button type="button" className="auth-btn-primary" onClick={entrar}>Intentar de nuevo</button>}
        {error && <p className="auth-foot"><Link className="auth-link" to="/">Volver</Link></p>}
      </div>
    </div>
  );
}
