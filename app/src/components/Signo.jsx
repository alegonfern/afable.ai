import { useEffect, useRef } from 'react';
import { useInView, useReducedMotion } from 'framer-motion';

const entre = (v, a, b) => Math.min(b, Math.max(a, v));

/*
 * El signo de Afable en movimiento: el asterisco del logo (cuatro barras de 72 × 430) que gira. En
 * grande está hecho de puntos, iluminados desde arriba a la derecha y con una onda que los recorre;
 * en chico (`solido`) son las barras llenas, para que se lea. Lo usan la landing y la app.
 * Con `conScroll` no gira solo: sigue la página, una vuelta cada 800 px, y vuelve al subir.
 */
const BARRA = 72 / 430;
const enAsterisco = (x, y) => [0, 1, 2, 3].some((k) => {
  const a = (k * Math.PI) / 4;
  const u = x * Math.cos(a) + y * Math.sin(a);
  const v = y * Math.cos(a) - x * Math.sin(a);
  return Math.abs(u) <= BARRA && Math.abs(v) <= 1;
});

export function Signo({ size = 200, paso = 0.066, color = '36,36,36', solido = false, conScroll = false }) {
  const ref = useRef(null);
  const quieto = useReducedMotion();
  const visible = useInView(ref);
  useEffect(() => {
    const lienzo = ref.current;
    const ctx = lienzo.getContext('2d');
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    lienzo.width = size * dpr;
    lienzo.height = size * dpr;
    const radio = size * 0.47;
    const puntos = [];
    if (!solido) {
      const n = Math.ceil(1 / paso);
      for (let i = -n; i <= n; i += 1) {
        for (let j = -n; j <= n; j += 1) if (enAsterisco(i * paso, j * paso)) puntos.push([i * paso, j * paso]);
      }
    }
    const dibujar = (t) => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, size, size);
      ctx.translate(size / 2, size / 2);
      const giro = conScroll ? (t / 800) * 2 * Math.PI : t / (solido ? 1600 : 6500);
      if (solido) {
        ctx.fillStyle = `rgb(${color})`;
        ctx.rotate(giro);
        for (let k = 0; k < 4; k += 1) {
          ctx.fillRect(-radio * BARRA, -radio, 2 * radio * BARRA, 2 * radio);
          ctx.rotate(Math.PI / 4);
        }
        return;
      }
      const c = Math.cos(giro);
      const s = Math.sin(giro);
      for (const [px, py] of puntos) {
        const x = px * c - py * s;
        const y = px * s + py * c;
        const luz = entre(0.56 + (x - y) * 0.36, 0, 1);
        const onda = 0.5 + 0.5 * Math.sin(Math.hypot(x, y) * 5 - t / 620);
        const r = radio * paso * (0.2 + 0.24 * luz + 0.09 * onda);
        ctx.fillStyle = `rgba(${color},${0.2 + 0.78 * luz})`;
        ctx.beginPath();
        ctx.arc(x * radio, y * radio, r, 0, 7);
        ctx.fill();
      }
    };
    if (quieto) { dibujar(0); return undefined; }
    if (!visible) return undefined;
    let id;
    if (conScroll) {
      const seguir = () => { cancelAnimationFrame(id); id = requestAnimationFrame(() => dibujar(window.scrollY)); };
      dibujar(window.scrollY);
      window.addEventListener('scroll', seguir, { passive: true });
      return () => { cancelAnimationFrame(id); window.removeEventListener('scroll', seguir); };
    }
    const cuadro = (t) => { dibujar(t); id = requestAnimationFrame(cuadro); };
    id = requestAnimationFrame(cuadro);
    return () => cancelAnimationFrame(id);
  }, [size, paso, color, solido, conScroll, quieto, visible]);
  return <canvas ref={ref} aria-hidden="true" style={{ width: size, height: size, display: 'block' }} />;
}
