import { useCallback, useEffect, useMemo, useState } from 'react';
import { Box, Button, CircularProgress, IconButton, Typography } from '@mui/material';
import { ArrowDownLeft, ArrowUpRight, ChevronLeft, ChevronRight, Landmark } from 'lucide-react';
import PanelDetalle from '../../components/PanelDetalle';
import PestanasConteo from '../../components/PestanasConteo';
import { api } from '../../services/api';
import { TONOS } from '../../theme/tonos';
import PanelDocumento from './PanelDocumento';

/*
 * Finanzas › Calendario (30-12-2026): lo que falta cobrar, lo que falta pagar y el F29 sin pagar de
 * cada mes, en el día en que vence. Son los mismos datos de Por cobrar, Por pagar e Impuestos.
 */
const MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
const DIAS = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];
const CLASES = {
  cobrar: { plural: 'Cobros', tono: TONOS.menta, icono: ArrowDownLeft },
  pagar: { plural: 'Pagos', tono: TONOS.arena, icono: ArrowUpRight },
  impuesto: { plural: 'Impuestos', tono: TONOS.malva, icono: Landmark },
};
const NUM = { fontVariantNumeric: 'tabular-nums' };
const clp = (n) => `${n < 0 ? '−' : ''}$${Math.abs(Math.round(Number(n) || 0)).toLocaleString('es-CL')}`;
const iso = (a, m, d) => `${a}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
const hoyIso = () => { const h = new Date(); return iso(h.getFullYear(), h.getMonth(), h.getDate()); };
const enPalabras = (f) => { const [a, m, d] = f.split('-').map(Number); return `${d} de ${MESES[m - 1].toLowerCase()} de ${a}`; };

function Evento({ e, onClick, amplio = false }) {
  const { tono, icono: Icono, plural } = CLASES[e.clase];
  return (
    <Box component="button" type="button" onClick={onClick} aria-label={`${plural}: ${e.titulo}, ${clp(e.monto)}`} sx={{
      display: 'flex', alignItems: 'center', gap: 0.75, width: '100%', minWidth: 0, border: 0, cursor: onClick ? 'pointer' : 'default', textAlign: 'left', font: 'inherit',
      px: amplio ? 1.25 : 0.75, py: amplio ? 1 : 0.35, borderRadius: amplio ? '10px' : '6px', bgcolor: tono.suave, color: 'text.primary',
      transition: 'filter .15s', '&:hover': { filter: 'brightness(0.95)' }, '&:focus-visible': { outline: '2px solid var(--af-acento)' },
    }}>
      <Icono size={amplio ? 15 : 12} color={tono.color} style={{ flexShrink: 0 }} />
      <Box component="span" sx={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontSize: amplio ? '0.86rem' : '0.74rem' }}>{e.titulo}</Box>
      {amplio && <Box component="span" sx={{ fontSize: '0.86rem', fontWeight: 600, ...NUM }}>{clp(e.monto)}</Box>}
    </Box>
  );
}

export default function Calendario({ slug, esEditor }) {
  const hoy = hoyIso();
  const [mes, setMes] = useState(() => { const h = new Date(); return { a: h.getFullYear(), m: h.getMonth() }; });
  const [docs, setDocs] = useState(null);
  const [f29, setF29] = useState({});             // { año: filas }
  const [error, setError] = useState(false);
  const [clase, setClase] = useState('todo');
  const [dia, setDia] = useState(null);
  const [abierto, setAbierto] = useState(null);

  const cargar = useCallback(() => Promise.all(['cobrar', 'pagar'].map((t) => api.finanzas.cuentasPor(slug, t)))
    .then(([c, p]) => setDocs([
      ...c.data.documentos.map((d) => ({ clase: 'cobrar', id: `c${d.id}`, fecha: d.vence, titulo: d.razon_social, monto: d.monto, doc: d })),
      ...p.data.documentos.map((d) => ({ clase: 'pagar', id: `p${d.id}`, fecha: d.vence, titulo: d.razon_social, monto: d.monto, doc: d })),
    ])).catch(() => setError(true)), [slug]);
  useEffect(() => { cargar(); }, [cargar]);
  // El F29 de diciembre vence en enero: en enero hace falta también el año anterior.
  useEffect(() => {
    [mes.a, ...(mes.m === 0 ? [mes.a - 1] : [])].filter((a) => !f29[a]).forEach((a) => {
      api.finanzas.impuestos(slug, a).then(({ data }) => setF29((x) => ({ ...x, [a]: data.meses || [] }))).catch(() => setError(true));
    });
  }, [slug, mes]); // eslint-disable-line react-hooks/exhaustive-deps

  const prefijo = iso(mes.a, mes.m, 1).slice(0, 8);
  const delMes = useMemo(() => [
    ...(docs || []),
    ...Object.values(f29).flat().filter((x) => !x.pagado)
      .map((x) => ({ clase: 'impuesto', id: `f${x.anio}-${x.mes}`, fecha: x.vence, titulo: `F29 de ${MESES[x.mes - 1].toLowerCase()}`, monto: x.estimado })),
  ].filter((e) => e.fecha.startsWith(prefijo)).sort((a, b) => a.fecha.localeCompare(b.fecha) || b.monto - a.monto), [docs, f29, prefijo]);
  const visibles = clase === 'todo' ? delMes : delMes.filter((e) => e.clase === clase);
  const porDia = {};
  visibles.forEach((e) => { (porDia[e.fecha] ||= []).push(e); });

  if (error && !docs) return <Typography sx={{ textAlign: 'center', py: 6, color: 'text.secondary' }}>No se pudo cargar el calendario. Recargue la página.</Typography>;
  if (!docs) return <CircularProgress size={20} sx={{ m: 'auto' }} />;

  const vacios = (new Date(mes.a, mes.m, 1).getDay() + 6) % 7;      // la semana parte el lunes
  const cuantos = new Date(mes.a, mes.m + 1, 0).getDate();
  const celdas = [...Array(vacios).fill(null), ...Array.from({ length: cuantos }, (_, i) => i + 1)];
  while (celdas.length % 7) celdas.push(null);
  const mover = (n) => { const x = new Date(mes.a, mes.m + n, 1); setMes({ a: x.getFullYear(), m: x.getMonth() }); setDia(null); };
  const irAHoy = () => { const h = new Date(); setMes({ a: h.getFullYear(), m: h.getMonth() }); };
  const abrir = (e) => { if (e.doc) { setDia(null); setAbierto(e); } else { setAbierto(null); setDia(e.fecha); } };
  const abrirDia = (f) => { setAbierto(null); setDia(f); };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
        <Typography component="h2" sx={{ fontFamily: 'var(--af-titulos)', fontWeight: 600, fontSize: '1.5rem', minWidth: 210 }}>{MESES[mes.m]} {mes.a}</Typography>
        <IconButton size="small" onClick={() => mover(-1)} aria-label="Mes anterior"><ChevronLeft size={18} /></IconButton>
        <IconButton size="small" onClick={() => mover(1)} aria-label="Mes siguiente"><ChevronRight size={18} /></IconButton>
        <Button size="small" variant="outlined" onClick={irAHoy}>Hoy</Button>
        <Box sx={{ flex: 1 }} />
        <PestanasConteo etiqueta="Qué mostrar" valor={clase} onChange={setClase}
          opciones={[['todo', 'Todo', delMes.length], ...Object.entries(CLASES).map(([k, c]) => [k, c.plural, delMes.filter((e) => e.clase === k).length])]} />
      </Box>

      <Box sx={{ display: 'flex', gap: 3, flexWrap: 'wrap' }}>
        {Object.entries(CLASES).map(([k, c]) => (
          <Box key={k} sx={{ display: 'flex', alignItems: 'baseline', gap: 1 }}>
            <Box sx={{ width: 9, height: 9, borderRadius: '3px', bgcolor: c.tono.color }} />
            <Typography sx={{ fontSize: '0.84rem', color: 'text.secondary' }}>{c.plural}{k === 'impuesto' ? ' (estimado)' : ''}</Typography>
            <Typography sx={{ fontWeight: 600, fontSize: '0.95rem', ...NUM }}>{clp(delMes.filter((e) => e.clase === k).reduce((s, e) => s + e.monto, 0))}</Typography>
          </Box>
        ))}
      </Box>

      {/* La grilla del mes; en el teléfono, la lista por día. */}
      <Box sx={{ display: { xs: 'none', md: 'block' }, borderRadius: '16px', overflow: 'hidden', bgcolor: 'background.paper', boxShadow: 'var(--af-sombra)' }}>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(7, minmax(0, 1fr))', bgcolor: 'action.hover' }}>
          {DIAS.map((d) => <Typography key={d} sx={{ px: 1.25, py: 1, fontSize: '0.78rem', color: 'text.secondary', fontWeight: 500 }}>{d}</Typography>)}
        </Box>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(7, minmax(0, 1fr))' }}>
          {celdas.map((d, i) => {
            const f = d && iso(mes.a, mes.m, d);
            const lista = porDia[f] || [];
            const muestra = lista.length > 3 ? 2 : 3;
            return (
              <Box key={f || `v${i}`} sx={{
                minHeight: 104, p: 0.75, display: 'flex', flexDirection: 'column', gap: 0.4, borderTop: '1px solid', borderColor: 'divider',
                borderRight: i % 7 < 6 ? '1px solid' : 'none', borderRightColor: 'divider', bgcolor: d ? 'transparent' : 'action.hover',
              }}>
                {d && (
                  <Box sx={{ width: 24, height: 24, borderRadius: '7px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.8rem', fontWeight: f === hoy ? 600 : 400, ...NUM,
                    bgcolor: f === hoy ? 'var(--af-acento)' : 'transparent', color: f === hoy ? 'var(--af-sobre-acento)' : f < hoy ? 'text.secondary' : 'text.primary' }}>{d}</Box>
                )}
                {lista.slice(0, muestra).map((e) => <Evento key={e.id} e={e} onClick={() => abrir(e)} />)}
                {lista.length > muestra && (
                  <Box component="button" type="button" onClick={() => abrirDia(f)} sx={{ border: 0, bgcolor: 'transparent', font: 'inherit', fontSize: '0.74rem', color: 'text.secondary', cursor: 'pointer', textAlign: 'left', px: 0.75, '&:hover': { color: 'text.primary' } }}>
                    {lista.length - muestra} más
                  </Box>
                )}
              </Box>
            );
          })}
        </Box>
      </Box>
      <Box sx={{ display: { xs: 'flex', md: 'none' }, flexDirection: 'column', gap: 2 }}>
        {Object.entries(porDia).map(([f, lista]) => (
          <Box key={f}>
            <Typography sx={{ fontSize: '0.82rem', color: 'text.secondary', mb: 0.75 }}>{enPalabras(f)}</Typography>
            <Box sx={{ display: 'grid', gap: 0.75 }}>{lista.map((e) => <Evento key={e.id} e={e} amplio onClick={() => abrir(e)} />)}</Box>
          </Box>
        ))}
      </Box>
      {visibles.length === 0 && <Typography sx={{ fontSize: '0.86rem', color: 'text.secondary', textAlign: 'center' }}>Nada vence este mes.</Typography>}

      {dia && (
        <PanelDetalle titulo={enPalabras(dia)} onCerrar={() => setDia(null)}>
          <Box sx={{ display: 'grid', gap: 0.75 }}>
            {(porDia[dia] || []).map((e) => (e.doc
              ? <Evento key={e.id} e={e} amplio onClick={() => abrir(e)} />
              : <Box key={e.id}><Evento e={e} amplio /><Typography sx={{ fontSize: '0.78rem', color: 'text.secondary', mt: 0.5 }}>Monto estimado con los documentos cargados.</Typography></Box>))}
          </Box>
        </PanelDetalle>
      )}
      {abierto && (
        <PanelDocumento slug={slug} doc={abierto.doc} tipo={abierto.clase} esEditor={esEditor}
          onCerrar={() => setAbierto(null)} onHecho={() => { setAbierto(null); cargar(); }} />
      )}
    </Box>
  );
}
