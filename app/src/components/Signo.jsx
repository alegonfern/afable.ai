import { useEffect, useRef } from 'react';
import { useInView, useReducedMotion } from 'framer-motion';
import { BARRA, crearRed, dibujarLuz, dibujarRed, enAsterisco } from './signoFormas';

const entre = (v, a, b) => Math.min(b, Math.max(a, v));

/*
 * El signo de Afable en movimiento: el asterisco del logo (cuatro barras de 72 × 430) que gira. En
 * grande está hecho de puntos, iluminados desde arriba a la derecha y con una onda que los recorre;
 * en chico (`solido`) son las barras llenas, para que se lea. Lo usan la landing y la app.
 * Con `conScroll` no gira solo: sigue la página, una vuelta cada 800 px, y vuelve al subir.
 * `forma` cambia los puntos por la red neuronal ('red') o la luz viva ('luz'): ver signoFormas.js.
 * Con `respira` se prende y se apaga como un pulmón: crece al inhalar y se encoge al exhalar.
 */
const VUELTA = 800;
const CICLO = 5600;       // una respiración, en ms: inhala en el 42 % y exhala más lento
const aliento = (ms) => {
  const f = (ms % CICLO) / CICLO;
  return 0.5 - 0.5 * Math.cos(Math.PI * (f < 0.42 ? f / 0.42 : 1 + (f - 0.42) / 0.58));
};

export function Signo({ size = 200, paso = 0.066, color = '36,36,36', solido = false, conScroll = false, respira = false, vuelta = VUELTA, forma = 'puntos' }) {
  const ref = useRef(null);
  const quieto = useReducedMotion();
  const visible = useInView(ref);
  useEffect(() => {
    const lienzo = ref.current;
    const ctx = lienzo.getContext('2d');
    // La luz es difusa y muy grande: con más resolución no se ve mejor y se mueve a saltos.
    const dpr = Math.min(window.devicePixelRatio || 1, forma === 'luz' && size > 900 ? 1 : 2);
    lienzo.width = size * dpr;
    lienzo.height = size * dpr;
    // La luz deja margen en el lienzo para su resplandor.
    const radio = size * (forma === 'luz' ? 0.38 : 0.47);
    const red = forma === 'red' ? crearRed(size < 120 ? 0.19 : size < 400 ? 0.075 : 0.066) : null;
    const puntos = [];
    if (!solido && forma === 'puntos') {
      const n = Math.ceil(1 / paso);
      for (let i = -n; i <= n; i += 1) {
        for (let j = -n; j <= n; j += 1) if (enAsterisco(i * paso, j * paso)) puntos.push([i * paso, j * paso]);
      }
    }
    const dibujar = (t, aire = 1, reloj = t) => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, size, size);
      ctx.translate(size / 2, size / 2);
      ctx.globalAlpha = 0.06 + 0.94 * aire;
      ctx.scale(0.9 + 0.1 * aire, 0.9 + 0.1 * aire);
      const giro = conScroll ? (t / vuelta) * 2 * Math.PI : t / (solido ? 1600 : red ? 14000 : 6500);
      if (forma !== 'puntos') {
        ctx.rotate(giro);
        if (red) dibujarRed(ctx, radio, reloj, color, red, size < 120 ? 3 : size < 400 ? 1.7 : 1, size < 120 ? 0.55 : undefined);
        else dibujarLuz(ctx, radio, reloj, dpr);
        return;
      }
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
    if (quieto) { dibujar(0, 1, 2350); return undefined; }
    if (!visible) return undefined;
    let id;
    if (respira) {
      const inicio = performance.now();
      const cuadro = (t) => {
        dibujar(conScroll ? window.scrollY : t, aliento(Math.max(0, t - inicio)), t);
        id = requestAnimationFrame(cuadro);
      };
      id = requestAnimationFrame(cuadro);
      return () => cancelAnimationFrame(id);
    }
    if (conScroll) {
      const seguir = () => { cancelAnimationFrame(id); id = requestAnimationFrame(() => dibujar(window.scrollY)); };
      dibujar(window.scrollY);
      window.addEventListener('scroll', seguir, { passive: true });
      return () => { cancelAnimationFrame(id); window.removeEventListener('scroll', seguir); };
    }
    const cuadro = (t) => { dibujar(t); id = requestAnimationFrame(cuadro); };
    id = requestAnimationFrame(cuadro);
    return () => cancelAnimationFrame(id);
  }, [size, paso, color, solido, conScroll, respira, vuelta, forma, quieto, visible]);
  return <canvas ref={ref} aria-hidden="true" style={{ width: size, height: size, display: 'block' }} />;
}
