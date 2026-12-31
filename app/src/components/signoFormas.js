/*
 * Las dos formas del asterisco que parecen una IA (31-12-2026): `red`, una red neuronal que se
 * enciende desde el centro (portada), y `luz`, un cuerpo que brilla por dentro (cierre).
 * Se dibujan centradas en el origen, con radio R en píxeles y t en milisegundos.
 */
const Q = Math.PI / 4;
export const BARRA = 72 / 430;
const ENCUENTRO = BARRA / Math.tan(Q / 2);      // donde se juntan dos brazos

export const enAsterisco = (x, y) => [0, 1, 2, 3].some((k) => {
  const u = x * Math.cos(k * Q) + y * Math.sin(k * Q);
  const v = y * Math.cos(k * Q) - x * Math.sin(k * Q);
  return Math.abs(u) <= BARRA && Math.abs(v) <= 1;
});

const enBrazo = (k, u, v) => [u * Math.cos(k * Q) - v * Math.sin(k * Q), u * Math.sin(k * Q) + v * Math.cos(k * Q)];

/* La red: nodos en el borde, para que se lea el logo, y otros repartidos adentro. */
export function crearRed(separacion) {
  let semilla = 7;                               // siempre la misma red
  const azar = () => { semilla = (semilla * 16807) % 2147483647; return semilla / 2147483647; };
  const nodos = [];
  const libre = (x, y, d) => nodos.every((n) => Math.hypot(n.x - x, n.y - y) > d);
  const poner = ([x, y], d) => { if (libre(x, y, d)) nodos.push({ x, y, s: azar() }); };
  const tramos = Math.max(3, Math.round((1 - ENCUENTRO) / (separacion * 1.25)));
  for (let k = 0; k < 8; k += 1) {
    for (let i = 0; i <= tramos; i += 1) {
      const u = ENCUENTRO + ((1 - ENCUENTRO) * i) / tramos;
      poner(enBrazo(k, u, -BARRA), 0.03);
      poner(enBrazo(k, u, BARRA), 0.03);
    }
    poner(enBrazo(k, 1, 0), 0.03);
  }
  for (let i = 0; i < 9000; i += 1) {
    const x = azar() * 2 - 1;
    const y = azar() * 2 - 1;
    if (enAsterisco(x, y)) poner([x, y], separacion);
  }
  const enlaces = [];
  const vistos = new Set();
  nodos.forEach((n, i) => {
    nodos.map((m, j) => [Math.hypot(n.x - m.x, n.y - m.y), j])
      .filter(([d, j]) => j !== i && d < separacion * 3)
      .sort((a, b) => a[0] - b[0]).slice(0, 5)
      .forEach(([, j]) => {
        const m = nodos[j];
        const clave = i < j ? `${i}-${j}` : `${j}-${i}`;
        const mx = (n.x + m.x) / 2;
        const my = (n.y + m.y) / 2;
        if (vistos.has(clave) || !enAsterisco(mx * 0.995, my * 0.995)) return;
        vistos.add(clave);
        const [de, a] = Math.hypot(n.x, n.y) < Math.hypot(m.x, m.y) ? [n, m] : [m, n];
        enlaces.push({ de, a, r: Math.hypot(mx, my), s: azar() });
      });
  });
  return { nodos, enlaces };
}

/* En los tamaños chicos, `grosor` engorda nodos y líneas y `tenue` sube las conexiones en reposo. */
export function dibujarRed(ctx, R, t, color, { nodos, enlaces }, grosor, tenue = 0.34) {
  const onda = (r) => { const f = (((r - t / 2800) % 1) + 1) % 1; return f > 0.72 ? ((f - 0.72) / 0.28) ** 2 : 0; };
  const punto = (x, y, r, a) => {
    ctx.fillStyle = `rgba(${color},${a})`;
    ctx.beginPath();
    ctx.arc(x * R, y * R, r * R * grosor, 0, 7);
    ctx.fill();
  };
  for (const { de, a, r, s } of enlaces) {
    const l = onda(r * 0.9 + s * 0.08);
    ctx.strokeStyle = `rgba(${color},${tenue + (0.8 - tenue) * l})`;
    ctx.lineWidth = R * grosor * (0.0016 + 0.0022 * l);
    ctx.beginPath();
    ctx.moveTo(de.x * R, de.y * R);
    ctx.lineTo(a.x * R, a.y * R);
    ctx.stroke();
    const f = (t / 1500 + s * 7) % 5;           // una señal que viaja por el enlace
    if (f < 1) punto(de.x + (a.x - de.x) * f, de.y + (a.y - de.y) * f, 0.0045, Math.sin(Math.PI * f));
  }
  for (const { x, y, s } of nodos) {
    const l = onda(Math.hypot(x, y) * 0.9 + s * 0.08);
    if (l > 0.15) punto(x, y, 0.026, 0.13 * l);
    punto(x, y, 0.0055 + 0.006 * l, 0.5 + 0.5 * l);
  }
}

function silueta(ctx, R) {
  const m = BARRA / Math.sin(Q / 2);
  ctx.beginPath();
  for (let k = 0; k < 8; k += 1) {
    for (const v of [-BARRA, BARRA]) { const [x, y] = enBrazo(k, 1, v); ctx.lineTo(x * R, y * R); }
    ctx.lineTo(Math.cos((k + 0.5) * Q) * m * R, Math.sin((k + 0.5) * Q) * m * R);
  }
  ctx.closePath();
}

/* Pensada para fondo oscuro. `dpr` porque el desenfoque no sigue la escala del lienzo. */
export function dibujarLuz(ctx, R, t, dpr) {
  ctx.save();
  ctx.shadowColor = 'rgba(255,255,255,.55)';
  ctx.shadowBlur = R * 0.16 * dpr;
  ctx.fillStyle = '#2a2a2a';
  silueta(ctx, R);
  ctx.fill();
  ctx.restore();
  ctx.save();
  silueta(ctx, R);
  ctx.clip();
  for (let i = 0; i < 7; i += 1) {
    const a = (t / (2600 + i * 420)) * (i % 2 ? 1 : -1) + i * 2.1;
    const d = 0.28 + 0.36 * Math.sin(t / 2100 + i * 1.7) ** 2;
    const x = Math.cos(a) * d * R;
    const y = Math.sin(a) * d * R;
    const g = ctx.createRadialGradient(x, y, 0, x, y, R * (0.42 + 0.1 * Math.sin(t / 1700 + i)));
    const sombra = i % 3 === 2;
    g.addColorStop(0, sombra ? 'rgba(17,17,17,.7)' : 'rgba(255,255,255,.85)');
    g.addColorStop(1, sombra ? 'rgba(17,17,17,0)' : 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(-R, -R, 2 * R, 2 * R);
  }
  ctx.restore();
}
