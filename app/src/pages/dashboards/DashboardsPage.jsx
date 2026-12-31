import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import GridLayout, { useContainerWidth } from 'react-grid-layout';
import 'react-grid-layout/css/styles.css';
import 'react-resizable/css/styles.css';
import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip as RTooltip, XAxis, YAxis,
} from 'recharts';
import {
  Box, Button, Checkbox, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle, IconButton,
  Menu, MenuItem, TextField, Tooltip, Typography,
} from '@mui/material';
import {
  GripHorizontal, LayoutDashboard, MessageSquare, MoreHorizontal, Plus, RefreshCw, Trash2, X,
} from 'lucide-react';
import { toast } from 'react-toastify';
import PageHeader from '../../components/PageHeader';
import { useWorkspace } from '../../context/WorkspaceContext';
import { api } from '../../services/api';
import { tonoModulo } from '../../theme/tonos';

/*
 * Dashboards (19-11-2026). Se crean desde el chat ("créame un dashboard de cobranza y caja") o aquí,
 * con indicadores del catálogo del servidor (apps/tableros/catalogo.py). El servidor los recalcula cada
 * hora; esta pantalla vuelve a pedirlos cada 5 minutos para mostrar la foto nueva apenas exista.
 */

const CADA_MS = 5 * 60 * 1000;
const ANCHO_MOVIL = 720;
const GRUPOS = { ventas: 'Ventas', compras: 'Compras', finanzas: 'Finanzas', contabilidad: 'Contabilidad', inventario: 'Inventario' };
const COLOR_SERIES = ['var(--af-acento, #0b0b0f)', '#a3a6af', '#5c7a62'];

// ── Formatos ──────────────────────────────────────────────────────────────────

const pesos = new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 });
const numero = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 1 });

function formatear(valor, formato, { signo = false } = {}) {
  if (valor === null || valor === undefined || valor === '') return '—';
  if (formato === 'texto') return String(valor);
  if (formato === 'clp') return pesos.format(valor);
  if (formato === 'pct') return `${signo && valor > 0 ? '+' : ''}${numero.format(valor)}%`;
  return numero.format(valor);
}

function corto(valor, formato) {
  if (formato === 'pct') return `${numero.format(valor)}%`;
  if (formato !== 'clp') return numero.format(valor);
  const a = Math.abs(valor);
  if (a >= 1e9) return `$${numero.format(valor / 1e9)} mil M`;
  if (a >= 1e6) return `$${numero.format(valor / 1e6)} M`;
  if (a >= 1e3) return `$${numero.format(Math.round(valor / 1e3))} mil`;
  return pesos.format(valor);
}

const hora = (iso) => (iso ? new Date(iso).toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' }) : '');

// ── Cómo se dibuja cada indicador ─────────────────────────────────────────────

function Cifras({ datos }) {
  return (
    <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 2, alignContent: 'start' }}>
      {datos.cifras.map((c) => (
        <Box key={c.etiqueta} sx={{ minWidth: 0 }}>
          <Typography sx={{ fontSize: '0.74rem', color: 'text.secondary', lineHeight: 1.3 }}>{c.etiqueta}</Typography>
          <Typography sx={{
            fontSize: c.destacado ? '1.55rem' : '1.05rem', fontWeight: c.destacado ? 600 : 500, lineHeight: 1.25,
            fontVariantNumeric: 'tabular-nums', mt: 0.25, letterSpacing: '-0.02em',
            color: c.signo && c.valor < 0 ? '#b42318' : 'text.primary',
          }}>
            {formatear(c.valor, c.formato, { signo: c.signo })}
          </Typography>
          {c.detalle && <Typography sx={{ fontSize: '0.72rem', color: 'text.disabled', mt: 0.25 }}>{c.detalle}</Typography>}
        </Box>
      ))}
    </Box>
  );
}

function Serie({ datos, visual }) {
  const filas = datos.puntos.map((p) => Object.fromEntries([['etiqueta', p.etiqueta], ...datos.series.map((s, i) => [s, p.valores[i]])]));
  const Grafico = visual === 'lineas' ? LineChart : BarChart;
  return (
    <ResponsiveContainer width="100%" height="100%">
      <Grafico data={filas} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="rgba(127,127,127,0.15)" />
        <XAxis dataKey="etiqueta" tickLine={false} axisLine={false} tick={{ fontSize: 11, fill: '#8a8d96' }} />
        <YAxis tickLine={false} axisLine={false} width={64} tick={{ fontSize: 11, fill: '#8a8d96' }}
          tickFormatter={(v) => corto(v, datos.formato)} />
        <RTooltip formatter={(v) => formatear(v, datos.formato)} cursor={{ fill: 'rgba(127,127,127,0.08)' }}
          contentStyle={{ borderRadius: 10, fontSize: 12 }} />
        {datos.series.length > 1 && <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12 }} />}
        {datos.series.map((s, i) => (visual === 'lineas'
          ? <Line key={s} dataKey={s} stroke={COLOR_SERIES[i]} strokeWidth={2} dot={false} connectNulls />
          : <Bar key={s} dataKey={s} fill={COLOR_SERIES[i]} radius={[4, 4, 0, 0]} maxBarSize={36} />))}
      </Grafico>
    </ResponsiveContainer>
  );
}

function Lista({ datos }) {
  return (
    <Box>
      {datos.filas.map((f, i) => (
        <Box key={`${f.etiqueta}-${i}`} sx={{ display: 'grid', gridTemplateColumns: datos.formato === 'texto' ? '1fr' : '1fr auto',
          gap: 1.5, py: 0.85, borderTop: i ? '1px solid' : 0, borderColor: 'divider' }}>
          <Box sx={{ minWidth: 0 }}>
            <Typography sx={{ fontSize: '0.84rem', fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {f.etiqueta}
            </Typography>
            {(f.detalle || datos.formato === 'texto') && (
              <Typography sx={{ fontSize: '0.74rem', color: 'text.secondary' }}>
                {datos.formato === 'texto' ? f.valor : f.detalle}
              </Typography>
            )}
          </Box>
          {datos.formato !== 'texto' && (
            <Typography sx={{ fontSize: '0.84rem', fontVariantNumeric: 'tabular-nums' }}>{formatear(f.valor, datos.formato)}</Typography>
          )}
        </Box>
      ))}
    </Box>
  );
}

function Cuerpo({ ind }) {
  if (ind.error) return <Typography sx={{ fontSize: '0.84rem', color: 'text.secondary' }}>{ind.error}</Typography>;
  const d = ind.datos;
  if (!d) return <CircularProgress size={18} sx={{ color: 'text.disabled' }} />;
  if (d.vacio) return <Typography sx={{ fontSize: '0.84rem', color: 'text.secondary', lineHeight: 1.55 }}>{d.vacio}</Typography>;
  if (d.cifras) return <Cifras datos={d} />;
  if (d.puntos) return <Serie datos={d} visual={ind.visual} />;
  if (d.filas) return <Lista datos={d} />;
  return null;
}

function Tarjeta({ ind, editable, arrastrable = editable, onQuitar }) {
  const tono = tonoModulo(ind.grupo);
  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', border: '1px solid', borderColor: 'divider',
      borderRadius: '14px', bgcolor: 'background.paper', overflow: 'hidden' }}>
      <Box className="dash-asa" sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.75, py: 1.1,
        cursor: arrastrable ? 'grab' : 'default', '&:hover .dash-acciones': { opacity: 1 } }}>
        <Box component="span" sx={{ px: 0.75, py: 0.1, borderRadius: '6px', fontSize: '0.68rem', fontWeight: 600,
          color: tono.color, bgcolor: tono.suave }}>{GRUPOS[ind.grupo] || ''}</Box>
        <Typography sx={{ flex: 1, minWidth: 0, fontSize: '0.86rem', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {ind.nombre}
        </Typography>
        {editable && (
          <Box className="dash-acciones" sx={{ display: 'flex', alignItems: 'center', gap: 0.25, opacity: { xs: 1, md: 0 }, transition: 'opacity .15s' }}>
            {arrastrable && <GripHorizontal size={14} color="#a3a6af" />}
            <Tooltip title="Quitar del dashboard">
              <IconButton size="small" onMouseDown={(e) => e.stopPropagation()} onClick={() => onQuitar(ind)} sx={{ p: 0.4 }}>
                <X size={13} />
              </IconButton>
            </Tooltip>
          </Box>
        )}
      </Box>
      <Box sx={{ flex: 1, minHeight: 0, px: 1.75, pb: 1.5, overflow: 'auto' }}>
        <Cuerpo ind={ind} />
      </Box>
    </Box>
  );
}

// ── Elegir indicadores del catálogo ───────────────────────────────────────────

function ElegirIndicadores({ abierto, titulo, conNombre, excluir = [], boton, onCerrar, onListo }) {
  const { slug } = useWorkspace();
  const [catalogo, setCatalogo] = useState([]);
  const [elegidos, setElegidos] = useState([]);
  const [nombre, setNombre] = useState('');
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    if (!abierto || !slug) return;
    setElegidos([]);
    setNombre('');
    api.getDashboardsCatalogo(slug).then(({ data }) => setCatalogo(data)).catch(() => {});
  }, [abierto, slug]);

  const alternar = (clave) => setElegidos((xs) => (xs.includes(clave) ? xs.filter((x) => x !== clave) : [...xs, clave]));
  const listo = async () => {
    setGuardando(true);
    try { await onListo({ nombre: nombre.trim(), indicadores: elegidos }); } finally { setGuardando(false); }
  };

  return (
    <Dialog open={abierto} onClose={onCerrar} maxWidth="sm" fullWidth>
      <DialogTitle sx={{ fontSize: '1.05rem', fontWeight: 600 }}>{titulo}</DialogTitle>
      <DialogContent dividers>
        {conNombre && (
          <TextField autoFocus fullWidth size="small" label="Nombre" placeholder="Por ejemplo: Cobranza y caja"
            value={nombre} onChange={(e) => setNombre(e.target.value)} sx={{ mb: 2 }} />
        )}
        {catalogo.map((g) => (
          <Box key={g.grupo} sx={{ mb: 1.5 }}>
            <Typography sx={{ fontSize: '0.72rem', fontWeight: 600, color: 'text.secondary', textTransform: 'uppercase', letterSpacing: '0.06em', mb: 0.5 }}>
              {g.nombre}
            </Typography>
            {g.indicadores.filter((x) => !excluir.includes(x.clave)).map((x) => (
              <Box key={x.clave} onClick={() => alternar(x.clave)} sx={{ display: 'flex', alignItems: 'flex-start', gap: 1, py: 0.4,
                cursor: 'pointer', borderRadius: '8px', '&:hover': { bgcolor: 'action.hover' } }}>
                <Checkbox size="small" checked={elegidos.includes(x.clave)} sx={{ p: 0.5 }} />
                <Box sx={{ pt: 0.4 }}>
                  <Typography sx={{ fontSize: '0.86rem', fontWeight: 500 }}>{x.nombre}</Typography>
                  <Typography sx={{ fontSize: '0.76rem', color: 'text.secondary' }}>{x.descripcion}</Typography>
                </Box>
              </Box>
            ))}
          </Box>
        ))}
      </DialogContent>
      <DialogActions sx={{ px: 3, py: 1.5 }}>
        <Typography sx={{ flex: 1, fontSize: '0.8rem', color: 'text.secondary' }}>
          {elegidos.length ? `${elegidos.length} elegidos` : ''}
        </Typography>
        <Button onClick={onCerrar} color="inherit">Cancelar</Button>
        <Button variant="contained" disableElevation onClick={listo}
          disabled={guardando || !elegidos.length || (conNombre && !nombre.trim())}>
          {boton}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

// ── La lista de dashboards ────────────────────────────────────────────────────

function Lista_({ slug, esEditor }) {
  const navigate = useNavigate();
  const [lista, setLista] = useState(null);
  const [nuevo, setNuevo] = useState(false);

  useEffect(() => {
    if (!slug) return;
    api.getDashboards(slug).then(({ data }) => setLista(data)).catch(() => setLista([]));
  }, [slug]);

  const crear = async ({ nombre, indicadores }) => {
    try {
      const { data } = await api.crearDashboard(slug, { nombre, indicadores });
      navigate(`/app/dashboards/${data.id}`);
    } catch (e) {
      toast.error(e.response?.data?.error || 'No se pudo crear el dashboard.');
    }
  };

  return (
    <>
      <PageHeader title="Dashboards" back="/app" backLabel="Inicio" actions={esEditor && (
        <Button size="small" variant="contained" disableElevation startIcon={<Plus size={14} />} onClick={() => setNuevo(true)}
          sx={{ borderRadius: '10px', textTransform: 'none' }}>
          Nuevo dashboard
        </Button>
      )} />
      <Box sx={{ flex: 1, overflow: 'auto', px: { xs: 2, md: 3 }, py: 2.5 }}>
        {lista === null && <CircularProgress size={20} sx={{ color: 'text.disabled' }} />}
        {lista?.length === 0 && (
          <Box sx={{ maxWidth: 460, mx: 'auto', mt: 8, textAlign: 'center' }}>
            <LayoutDashboard size={28} color="#a3a6af" />
            <Typography sx={{ fontSize: '1.05rem', fontWeight: 600, mt: 1.5 }}>Todavía no hay dashboards</Typography>
            <Typography sx={{ fontSize: '0.88rem', color: 'text.secondary', mt: 1, lineHeight: 1.6 }}>
              Pídale uno al chat, por ejemplo: «Créame un dashboard de cobranza y caja». Queda aquí y sus datos se
              actualizan cada hora.
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, justifyContent: 'center', mt: 2.5 }}>
              <Button variant="contained" disableElevation startIcon={<MessageSquare size={14} />} onClick={() => navigate('/app/chat')}
                sx={{ borderRadius: '10px', textTransform: 'none' }}>
                Pedirlo en el chat
              </Button>
              {esEditor && (
                <Button variant="outlined" color="inherit" onClick={() => setNuevo(true)} sx={{ borderRadius: '10px', textTransform: 'none' }}>
                  Armarlo aquí
                </Button>
              )}
            </Box>
          </Box>
        )}
        {lista?.length > 0 && (
          <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 1.5 }}>
            {lista.map((d) => (
              <Box key={d.id} onClick={() => navigate(`/app/dashboards/${d.id}`)} sx={{ p: 2, border: '1px solid', borderColor: 'divider',
                borderRadius: '14px', cursor: 'pointer', bgcolor: 'background.paper', '&:hover': { borderColor: 'text.disabled' } }}>
                <LayoutDashboard size={16} color="#a3a6af" />
                <Typography sx={{ fontSize: '0.95rem', fontWeight: 600, mt: 1 }}>{d.nombre}</Typography>
                <Typography sx={{ fontSize: '0.78rem', color: 'text.secondary', mt: 0.25 }}>
                  {d.indicadores} indicadores{d.origen === 'chat' ? ' · creado desde el chat' : ''}
                </Typography>
              </Box>
            ))}
          </Box>
        )}
      </Box>
      <ElegirIndicadores abierto={nuevo} titulo="Nuevo dashboard" conNombre boton="Crear dashboard"
        onCerrar={() => setNuevo(false)} onListo={crear} />
    </>
  );
}

// ── Un dashboard ──────────────────────────────────────────────────────────────

function Detalle({ slug, id, esEditor }) {
  const navigate = useNavigate();
  const [d, setD] = useState(null);
  const [actualizando, setActualizando] = useState(false);
  const [agregar, setAgregar] = useState(false);
  const [menu, setMenu] = useState(null);
  const { width, containerRef, mounted } = useContainerWidth();
  const guardarPos = useRef(null);

  const cargar = useCallback(() => api.getDashboardDetalle(slug, id).then(({ data }) => setD(data))
    .catch((e) => { if (e.response?.status === 404) navigate('/app/dashboards', { replace: true }); }), [slug, id, navigate]);

  useEffect(() => {
    if (!slug) return undefined;
    cargar();
    const t = setInterval(cargar, CADA_MS);
    const alVolver = () => { if (document.visibilityState === 'visible') cargar(); };
    document.addEventListener('visibilitychange', alVolver);
    return () => { clearInterval(t); document.removeEventListener('visibilitychange', alVolver); };
  }, [slug, cargar]);

  const layout = useMemo(() => (d?.indicadores || []).map((i) => ({
    i: String(i.id), x: i.x, y: i.y, w: i.w, h: i.h, minW: 3, minH: 2,
  })), [d]);

  const alMover = (nuevo) => {
    if (!esEditor || !d) return;
    const cambios = nuevo.filter((n) => {
      const v = d.indicadores.find((i) => String(i.id) === n.i);
      return v && (v.x !== n.x || v.y !== n.y || v.w !== n.w || v.h !== n.h);
    });
    if (!cambios.length) return;
    setD((prev) => ({ ...prev, indicadores: prev.indicadores.map((i) => {
      const n = nuevo.find((x) => x.i === String(i.id));
      return n ? { ...i, x: n.x, y: n.y, w: n.w, h: n.h } : i;
    }) }));
    clearTimeout(guardarPos.current);
    guardarPos.current = setTimeout(() => {
      api.editarDashboard(slug, id, { posiciones: nuevo.map((n) => ({ id: Number(n.i), x: n.x, y: n.y, w: n.w, h: n.h })) })
        .catch(() => toast.error('No se pudo guardar el orden.'));
    }, 600);
  };

  const actualizar = async () => {
    setActualizando(true);
    try { setD((await api.actualizarDashboard(slug, id)).data); } finally { setActualizando(false); }
  };

  const quitar = async (ind) => {
    setD((await api.quitarIndicador(slug, id, ind.id)).data);
  };

  const sumar = async ({ indicadores }) => {
    try {
      setD((await api.agregarIndicadores(slug, id, indicadores)).data);
      setAgregar(false);
    } catch (e) {
      toast.error(e.response?.data?.error || 'No se pudieron agregar.');
    }
  };

  const renombrar = async () => {
    setMenu(null);
    const nombre = window.prompt('Nuevo nombre del dashboard', d.nombre);
    if (nombre && nombre.trim() && nombre.trim() !== d.nombre) setD((await api.editarDashboard(slug, id, { nombre: nombre.trim() })).data);
  };

  const borrar = async () => {
    setMenu(null);
    if (!window.confirm(`¿Borrar el dashboard «${d.nombre}»? No se puede deshacer.`)) return;
    await api.borrarDashboard(slug, id);
    navigate('/app/dashboards');
  };

  const movil = mounted && width < ANCHO_MOVIL;
  const proximo = d?.indicadores?.map((i) => i.proximo).filter(Boolean).sort()[0];

  return (
    <>
      <PageHeader title={d?.nombre || 'Dashboard'} crumbs={[{ label: 'Dashboards', to: '/app/dashboards' }]} back="/app/dashboards"
        backLabel="Inicio" actions={d && (
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            {d.calculado_en && (
              <Typography sx={{ fontSize: '0.76rem', color: 'text.secondary', display: { xs: 'none', sm: 'block' } }}>
                Actualizado {hora(d.calculado_en)}{proximo ? ` · próxima ${hora(proximo)}` : ''}
              </Typography>
            )}
            <Tooltip title="Actualizar ahora">
              <span>
                <IconButton size="small" onClick={actualizar} disabled={actualizando}>
                  {actualizando ? <CircularProgress size={14} /> : <RefreshCw size={15} />}
                </IconButton>
              </span>
            </Tooltip>
            {esEditor && (
              <>
                {movil ? (
                  <Tooltip title="Agregar indicador">
                    <IconButton size="small" onClick={() => setAgregar(true)}><Plus size={16} /></IconButton>
                  </Tooltip>
                ) : (
                  <Button size="small" variant="outlined" color="inherit" startIcon={<Plus size={14} />} onClick={() => setAgregar(true)}
                    sx={{ borderRadius: '10px', textTransform: 'none' }}>
                    Indicador
                  </Button>
                )}
                <IconButton size="small" onClick={(e) => setMenu(e.currentTarget)}><MoreHorizontal size={16} /></IconButton>
                <Menu anchorEl={menu} open={Boolean(menu)} onClose={() => setMenu(null)}>
                  <MenuItem onClick={renombrar} sx={{ fontSize: '0.86rem' }}>Cambiar nombre</MenuItem>
                  <MenuItem onClick={borrar} sx={{ fontSize: '0.86rem', color: '#b42318', gap: 1 }}><Trash2 size={14} /> Borrar dashboard</MenuItem>
                </Menu>
              </>
            )}
          </Box>
        )} />
      <Box ref={containerRef} sx={{ flex: 1, overflow: 'auto', px: { xs: 2, md: 3 }, py: 2.5 }}>
        {!d && <CircularProgress size={20} sx={{ color: 'text.disabled' }} />}
        {d && d.indicadores.length === 0 && (
          <Typography sx={{ color: 'text.secondary', fontSize: '0.9rem', textAlign: 'center', mt: 6 }}>
            Este dashboard no tiene indicadores. Agréguelos con el botón Indicador o pidiéndolo en el chat.
          </Typography>
        )}
        {d && movil && (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
            {d.indicadores.map((ind) => (
              <Box key={ind.id} sx={{ height: ind.visual === 'cifras' ? 'auto' : 300, minHeight: 150 }}>
                <Tarjeta ind={ind} editable={esEditor} arrastrable={false} onQuitar={quitar} />
              </Box>
            ))}
          </Box>
        )}
        {d && mounted && !movil && d.indicadores.length > 0 && (
          <GridLayout width={width - 1} layout={layout} onLayoutChange={alMover}
            gridConfig={{ cols: 12, rowHeight: 56, margin: [12, 12], containerPadding: [0, 0] }}
            dragConfig={{ enabled: esEditor, handle: '.dash-asa' }}
            resizeConfig={{ enabled: esEditor }}>
            {d.indicadores.map((ind) => (
              <div key={String(ind.id)}>
                <Tarjeta ind={ind} editable={esEditor} onQuitar={quitar} />
              </div>
            ))}
          </GridLayout>
        )}
      </Box>
      <ElegirIndicadores abierto={agregar} titulo="Agregar indicadores" boton="Agregar"
        excluir={(d?.indicadores || []).map((i) => i.clave)} onCerrar={() => setAgregar(false)} onListo={sumar} />
    </>
  );
}

export default function DashboardsPage() {
  const { id } = useParams();
  const { slug, esEditor } = useWorkspace();
  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', minWidth: 0 }}>
      {!slug ? (
        <Typography sx={{ m: 'auto', color: 'text.secondary' }}>Primero tiene que crear su empresa en Afable.</Typography>
      ) : id ? (
        <Detalle key={id} slug={slug} id={id} esEditor={esEditor} />
      ) : (
        <Lista_ slug={slug} esEditor={esEditor} />
      )}
    </Box>
  );
}
