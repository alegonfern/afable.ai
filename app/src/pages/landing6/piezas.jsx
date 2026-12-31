import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { motion, useInView, useReducedMotion } from 'framer-motion';
import { Signo } from '../../components/Signo';

export { Signo };

export const EASE = [0.22, 1, 0.36, 1];

// Una escena por fases: avanza mientras se ve y se repite. Con "reducir movimiento", el final.
export function useGuion(tiempos, total) {
  const ref = useRef(null);
  const visible = useInView(ref, { amount: 0.35 });
  const quieto = useReducedMotion();
  const [fase, setFase] = useState(0);
  const [vuelta, setVuelta] = useState(0);
  const clave = tiempos.join();
  useEffect(() => {
    if (quieto) { setFase(tiempos.length); return undefined; }
    if (!visible) return undefined;
    setFase(0);
    const relojes = tiempos.map((ms, i) => setTimeout(() => setFase(i + 1), ms));
    relojes.push(setTimeout(() => setVuelta((v) => v + 1), total));
    return () => relojes.forEach(clearTimeout);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [visible, quieto, vuelta, clave, total]);
  return { ref, fase, quieto };
}

const MS_LETRA = 34;
function Tecleo({ texto }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setN((v) => Math.min(v + 1, texto.length)), MS_LETRA);
    return () => clearInterval(t);
  }, [texto]);
  return <>{texto.slice(0, n)}<i className="c6-cursor" /></>;
}

export function Flecha({ size = 14, abajo = false }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={abajo ? 'M4 6l4 4 4-4' : 'M8 13V3M3.8 7.2 8 3l4.2 4.2'} />
    </svg>
  );
}

const aparece = {
  initial: { opacity: 0, y: 4, filter: 'blur(2px)' },
  animate: { opacity: 1, y: 0, filter: 'blur(0px)' },
  transition: { duration: 0.4, ease: EASE },
};

/*
 * El chat de Afable: se escribe el pedido, se envía, el agente trabaja, responde y muestra su
 * tarjeta. `tarjeta(confirmado)` se dibuja al final; el botón "Confirmar" se presiona solo.
 */
export function Conversa({ pedido, trabajando, hecho, respuesta, tarjeta, entrada, etiqueta }) {
  const fin = 500 + pedido.length * MS_LETRA;
  const { ref, fase, quieto } = useGuion([500, fin + 350, fin + 2100, fin + 2800, fin + 4700], fin + 9500);
  const E = quieto ? 'div' : motion.div;
  const anim = quieto ? {} : aparece;
  return (
    <div className="c6-conversa" ref={ref} role="img" aria-label={etiqueta}>
      <div className="c6-hilo" aria-hidden="true">
        {fase >= 2 && <E key="yo" className="c6-yo" {...anim}>{pedido}</E>}
        {fase >= 2 && (
          <E key="pasos" className={`c6-pasos${fase < 3 ? ' is-trabajando' : ''}`} {...anim}>
            <Signo size={13} solido /> {fase < 3 ? trabajando : hecho}
          </E>
        )}
        {fase >= 3 && <E key="r" className="c6-respuesta" {...anim}>{respuesta}</E>}
        {fase >= 4 && <E key="t" {...anim}>{tarjeta(fase >= 5)}</E>}
      </div>
      <div className="c6-entrada" aria-hidden="true">
        <span className={fase === 1 ? 'is-escrito' : ''}>{fase === 1 ? <Tecleo texto={pedido} /> : entrada}</span>
        <b className={fase === 1 ? 'is-listo' : ''}><Flecha /></b>
      </div>
    </div>
  );
}

/*
 * El mapa: lo que se conecta a la izquierda, los módulos a la derecha y Afable al centro. Las líneas
 * se dibujan al entrar en pantalla, por ellas corren pulsos y se encienden al señalar un punto.
 */
export function Mapa({ izquierda, derecha, activo, onActivo, tituloIzq, tituloDer }) {
  const ref = useRef(null);
  const quieto = useReducedMotion();
  const visto = useInView(ref, { once: true, amount: 0.3 });
  const [ancho, setAncho] = useState(1200);
  useLayoutEffect(() => {
    const medir = () => setAncho(ref.current.clientWidth);
    medir();
    const o = new ResizeObserver(medir);
    o.observe(ref.current);
    return () => o.disconnect();
  }, []);
  const chico = ancho < 640;
  const alto = chico ? 372 : 440;
  const cy = alto / 2;
  const cx = ancho / 2;
  const r = chico ? 42 : 64;
  const xIzq = chico ? 24 : ancho * 0.29;
  const xDer = ancho - xIzq;
  const y = (i, n) => cy + (i - (n - 1) / 2) * (chico ? 60 : 66);
  const nodos = [
    ...izquierda.map((d, i) => ({ ...d, lado: -1, i, n: izquierda.length })),
    ...derecha.map((d, i) => ({ ...d, lado: 1, i, n: derecha.length })),
  ].map((d) => {
    const ny = y(d.i, d.n);
    const fy = cy + (d.i - (d.n - 1) / 2) * 7;
    const x = d.lado < 0 ? xIzq : xDer;
    const borde = x - d.lado * 24;
    const llega = cx + d.lado * (r + (chico ? 8 : 28));
    const medio = (borde + llega) / 2;
    const dentro = cx + d.lado * (r - 14);
    const trazo = d.lado < 0
      ? `M${borde} ${ny}C${medio} ${ny} ${medio} ${fy} ${llega} ${fy}L${dentro} ${fy}`
      : `M${dentro} ${fy}L${llega} ${fy}C${medio} ${fy} ${medio} ${ny} ${borde} ${ny}`;
    return { ...d, x, ny, trazo };
  });
  return (
    <div className={`c6-mapa${chico ? ' is-chico' : ''}${activo ? ' hay-activo' : ''}`}>
      <div className="c6-mapa__titulos" aria-hidden="true">
        <span style={{ left: xIzq }}>{tituloIzq}</span><span style={{ left: xDer }}>{tituloDer}</span>
      </div>
      <div className="c6-mapa__lienzo" ref={ref} style={{ height: alto }}>
        <svg width={ancho} height={alto} aria-hidden="true">
          {nodos.map((d, k) => (
            <g key={d.id} className={activo === d.id ? 'is-activa' : ''}>
              <motion.path d={d.trazo} className="c6-linea"
                initial={quieto ? false : { pathLength: 0 }} animate={visto || quieto ? { pathLength: 1 } : {}}
                transition={{ duration: 0.9, delay: 0.06 * k, ease: 'easeInOut' }} />
              {!quieto && visto && (
                <path d={d.trazo} pathLength="100" className="c6-pulso"
                  style={{ animationDelay: `${1.4 + ((k * 1.7) % 6)}s` }} />
              )}
            </g>
          ))}
        </svg>
        {nodos.map((d, k) => (
          <motion.span key={d.id} className={`c6-nodo c6-nodo--${d.lado < 0 ? 'izq' : 'der'}${activo === d.id ? ' is-activo' : ''}`}
            style={{ left: d.x - 24, top: d.ny - 24 }}
            onMouseEnter={() => onActivo(d.id)} onMouseLeave={() => onActivo(null)}
            initial={quieto ? false : { opacity: 0, scale: 0.85 }} animate={visto || quieto ? { opacity: 1, scale: 1 } : {}}
            transition={{ duration: 0.4, delay: 0.06 * k, ease: EASE }}>
            <span className="c6-ficha">{d.icono}</span><em>{d.nombre}</em>
          </motion.span>
        ))}
        <span className="c6-centro" style={{ width: r * 2, height: r * 2, left: cx - r, top: cy - r }}>
          <Signo size={chico ? 68 : 104} forma="red" />
        </span>
      </div>
    </div>
  );
}

// El isotipo de Afable (el de LogoNegro.jsx, que no lo exporta), con el color del texto.
export function IsotipoNegro({ size, color }) {
  const mid = useId();
  return (
    <svg width={size} height={size} viewBox="0 0 120 120" fill="none" aria-hidden="true">
      <mask id={mid}>
        <rect width="120" height="120" fill="#fff" />
        <g transform="translate(60 60) scale(0.185) translate(-256 -256)" fill="#000">
          {[0, 45, 90, 135].map((g) => <rect key={g} x="220" y="41" width="72" height="430" transform={`rotate(${g} 256 256)`} />)}
        </g>
      </mask>
      <rect width="120" height="120" rx="27" fill={color} mask={`url(#${mid})`} />
    </svg>
  );
}
