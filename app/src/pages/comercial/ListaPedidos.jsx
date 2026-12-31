import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Box, Button, Chip, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle, InputBase, LinearProgress,
  Table, TableBody, TableCell, TableHead, TableRow, Tooltip, Typography,
} from '@mui/material';
import { AlertTriangle, Download, Plus, Search, Sparkles } from 'lucide-react';
import { toast } from 'react-toastify';
import { api } from '../../services/api';
import PestanasConteo from '../../components/PestanasConteo';
import PanelPedido from './PanelPedido';
import { BuscadorContacto, ChipEtapa, NUM, clp, descargar, dinero, fecha } from './comun';

// Las pestañas de cada lista (30-12-2026; antes, un filtro por etapa): qué falta hacer, con cuántas hay.
const hoy = () => new Date().toLocaleDateString('sv-SE');
const PESTANAS = {
  cotizaciones: () => [
    ['todas', 'Todas', () => true],
    ['sin-enviar', 'Sin enviar', (p) => p.estado === 'borrador'],
    ['enviadas', 'Enviadas', (p) => p.estado === 'enviado'],
    ['vencidas', 'Vencidas', (p) => Boolean(p.valida_hasta) && p.valida_hasta < hoy()],
  ],
  ordenes: (venta) => {
    const porEntregar = (p) => p.entregado_pct < 100;
    const pendiente = (p) => porEntregar(p) || p.por_facturar_clp > 0 || p.por_pagar_clp > 0;
    return [
      ['todas', 'Todas', () => true],
      ['por-entregar', venta ? 'Por entregar' : 'Por recibir', porEntregar],
      ['por-facturar', 'Por facturar', (p) => p.por_facturar_clp > 0],
      ['por-pagar', venta ? 'Por cobrar' : 'Por pagar', (p) => p.por_pagar_clp > 0],
      ['atrasadas', 'Atrasadas', (p) => porEntregar(p) && Boolean(p.fecha_compromiso) && p.fecha_compromiso < hoy()],
      ['completas', 'Completas', (p) => !pendiente(p)],
    ];
  },
};
const TOPE = 300;   // lo que trae el servidor como máximo (MAX_LISTA)

/*
 * Las cotizaciones u órdenes de un lado (venta o compra). Clic en una fila la abre al costado.
 * "Nueva" pide solo el cliente o proveedor: lo demás se completa en la ficha.
 */

export function NuevoPedido({ slug, tipo, modulo, onCerrar }) {
  const navigate = useNavigate();
  const [contacto, setContacto] = useState(null);
  const [creando, setCreando] = useState(false);
  const crear = async () => {
    setCreando(true);
    try {
      const { data } = await api.comercial.crearPedido(slug, { tipo, contacto });
      navigate(`/app/${modulo}/cotizaciones/${data.id}`);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'No se pudo crear.');
      setCreando(false);
    }
  };
  return (
    <Dialog open onClose={onCerrar} maxWidth="xs" fullWidth>
      <DialogTitle sx={{ fontWeight: 600 }}>{tipo === 'venta' ? 'Nueva cotización' : 'Nueva solicitud de cotización'}</DialogTitle>
      <DialogContent>
        <Typography sx={{ fontSize: '0.84rem', color: 'text.secondary', mb: 1.5 }}>
          {tipo === 'venta' ? '¿A quién le cotiza?' : '¿A qué proveedor le pide precio?'} Si es nuevo, escriba el nombre y créelo aquí.
        </Typography>
        <BuscadorContacto slug={slug} rol={tipo === 'venta' ? 'cliente' : 'proveedor'} value={contacto}
          onChange={(id) => setContacto(id)} autoFocus />
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onCerrar}>Cancelar</Button>
        <Button variant="contained" disabled={!contacto || creando} onClick={crear}>Crear</Button>
      </DialogActions>
    </Dialog>
  );
}

export default function ListaPedidos({ slug, tipo, modulo, vista, esEditor }) {
  // El documento abierto al costado va en la dirección (?ver=12): sirve volver atrás y compartir el enlace.
  const [params, setParams] = useSearchParams();
  const ver = params.get('ver');
  const abrir = (id) => setParams((x) => { const n = new URLSearchParams(x); n.set('ver', id); return n; }, { replace: Boolean(ver) });
  const cerrar = useCallback(() => setParams((x) => { const n = new URLSearchParams(x); n.delete('ver'); return n; }, { replace: true }), [setParams]);
  const [pedidos, setPedidos] = useState(null);
  const [q, setQ] = useState('');
  const [pestana, setPestana] = useState('todas');
  const [desde, setDesde] = useState('');
  const [hasta, setHasta] = useState('');
  const [error, setError] = useState(false);
  const [nuevo, setNuevo] = useState(false);
  useEffect(() => {
    setPedidos(null);
    setError(false);
    // Solo vale la respuesta de la última consulta: si se cambian los filtros rápido, una
    // respuesta anterior que llega tarde no pisa la lista filtrada.
    let vigente = true;
    const t = setTimeout(() => {
      api.comercial.pedidos(slug, { tipo, vista, q: q || undefined, desde: desde || undefined, hasta: hasta || undefined })
        .then(({ data }) => { if (vigente) setPedidos(data); }).catch(() => { if (vigente) setError(true); });
    }, q ? 250 : 0);
    return () => { vigente = false; clearTimeout(t); };
  }, [slug, tipo, vista, q, desde, hasta]);
  const filtrando = Boolean(q || pestana !== 'todas' || desde || hasta);

  const venta = tipo === 'venta';
  const esOrden = vista === 'ordenes';
  const pestanas = PESTANAS[vista](venta);
  const filas = pedidos?.filter(pestanas.find(([k]) => k === pestana)[2]);
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, border: '1px solid', borderColor: 'divider', borderRadius: '10px', px: 1.25, py: 0.5, flex: 1, minWidth: 220, maxWidth: 380, bgcolor: 'background.paper' }}>
          <Search size={15} style={{ opacity: 0.5 }} />
          <InputBase placeholder={`Buscar por número o ${venta ? 'cliente' : 'proveedor'}`} value={q}
            onChange={(e) => setQ(e.target.value)} sx={{ flex: 1, fontSize: '0.86rem' }} />
        </Box>
        <Box sx={{ flex: 1 }} />
        <Button size="small" variant="outlined" startIcon={<Download size={14} />}
          onClick={() => descargar(api.comercial.exportar(slug, 'pedidos', { tipo, vista }), `${venta ? 'Ventas' : 'Compras'} - ${vista}.xlsx`)}>
          Exportar
        </Button>
        {esEditor && (
          <Button variant="contained" size="small" startIcon={<Plus size={15} />} onClick={() => setNuevo(true)}>
            {venta ? 'Nueva cotización' : 'Nueva solicitud'}
          </Button>
        )}
      </Box>

      {/* Pestañas y fechas. */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
        <PestanasConteo valor={pestana} onChange={setPestana} tope={pedidos?.length >= TOPE}
          opciones={pestanas.map(([k, texto, cumple]) => [k, texto, pedidos ? pedidos.filter(cumple).length : null])} />
        <Box sx={{ flex: 1 }} />
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <InputBase type="date" value={desde} onChange={(e) => setDesde(e.target.value)} inputProps={{ 'aria-label': 'Desde' }}
            sx={{ border: '1px solid', borderColor: 'divider', borderRadius: '8px', px: 1, py: 0.25, fontSize: '0.84rem', bgcolor: 'background.paper' }} />
          <Typography sx={{ fontSize: '0.8rem', color: 'text.secondary' }}>a</Typography>
          <InputBase type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} inputProps={{ 'aria-label': 'Hasta' }}
            sx={{ border: '1px solid', borderColor: 'divider', borderRadius: '8px', px: 1, py: 0.25, fontSize: '0.84rem', bgcolor: 'background.paper' }} />
        </Box>
        {filtrando && <Button size="small" onClick={() => { setQ(''); setPestana('todas'); setDesde(''); setHasta(''); }}>Quitar filtros</Button>}
      </Box>

      {error ? (
        <Typography sx={{ textAlign: 'center', py: 6, color: 'text.secondary' }}>No se pudo cargar la lista. Recargue la página.</Typography>
      ) : !pedidos ? <CircularProgress size={20} sx={{ m: 'auto', mt: 4 }} /> : filas.length === 0 ? (
        <Box sx={{ textAlign: 'center', py: 8, color: 'text.secondary' }}>
          <Typography sx={{ fontSize: '0.92rem', mb: 0.5 }}>
            {filtrando ? 'Nada coincide con los filtros.' : esOrden
              ? `Todavía no hay órdenes de ${venta ? 'venta' : 'compra'}. Una ${venta ? 'cotización' : 'solicitud'} confirmada pasa a ser orden.`
              : `Todavía no hay ${venta ? 'cotizaciones' : 'solicitudes de cotización'}.`}
          </Typography>
          {!filtrando && <Typography sx={{ fontSize: '0.84rem' }}>También puede pedírsela al chat: «cotízale 10 sacos de cemento a Constructora Andes».</Typography>}
        </Box>
      ) : (
        <Box sx={{ borderRadius: '16px', overflow: 'auto', bgcolor: 'background.paper', boxShadow: 'var(--af-sombra)' }}>
          <Table size="small" sx={{ '& td, & th': { fontSize: '0.84rem', borderColor: 'divider', whiteSpace: 'nowrap' } }}>
            <TableHead>
              <TableRow sx={{ '& th': { color: 'text.secondary', fontWeight: 500, bgcolor: 'action.hover' } }}>
                <TableCell>Número</TableCell>
                <TableCell>Fecha</TableCell>
                <TableCell>{venta ? 'Cliente' : 'Proveedor'}</TableCell>
                <TableCell align="right">Total</TableCell>
                {esOrden && <TableCell>{venta ? 'Entregado' : 'Recibido'}</TableCell>}
                {esOrden && <TableCell align="right">Facturado</TableCell>}
                {esOrden && <TableCell align="right">{venta ? 'Cobrado' : 'Pagado'}</TableCell>}
                <TableCell>Etapa</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {filas.map((p) => (
                <TableRow key={p.id} hover selected={ver === String(p.id)} tabIndex={0} sx={{ cursor: 'pointer', '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'action.hover' } }}
                  onClick={() => abrir(p.id)} onKeyDown={(e) => { if (e.key === 'Enter') abrir(p.id); }}>
                  <TableCell sx={{ fontWeight: 500 }}>
                    {p.numero}
                    {p.origen === 'reposicion' && (
                      <Tooltip arrow title="La armó Afable para reponer stock">
                        <Chip size="small" icon={<Sparkles size={11} />} label="Afable" sx={{ ml: 1, height: 20, fontSize: '0.7rem' }} />
                      </Tooltip>
                    )}
                  </TableCell>
                  <TableCell>{fecha(p.fecha)}</TableCell>
                  <TableCell sx={{ maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis' }}>{p.contacto_nombre}</TableCell>
                  <TableCell align="right" sx={NUM}>
                    {dinero(p.total, p.moneda)}
                    {p.moneda !== 'CLP' && <Typography component="div" sx={{ fontSize: '0.72rem', color: 'text.secondary' }}>{clp(p.total_clp)}</Typography>}
                  </TableCell>
                  {esOrden && (
                    <TableCell sx={{ minWidth: 120 }}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <LinearProgress variant="determinate" value={p.entregado_pct} sx={{ flex: 1, height: 5, borderRadius: 3 }} />
                        <Typography sx={{ fontSize: '0.76rem', color: 'text.secondary', width: 34 }}>{p.entregado_pct}%</Typography>
                      </Box>
                    </TableCell>
                  )}
                  {esOrden && (
                    <TableCell align="right" sx={NUM}>
                      {clp(p.facturado_clp)}
                      {p.diferencias.length > 0 && (
                        <Tooltip arrow title={p.diferencias.join(' ')}>
                          <AlertTriangle size={14} style={{ color: '#c77700', marginLeft: 6, verticalAlign: -2 }} />
                        </Tooltip>
                      )}
                    </TableCell>
                  )}
                  {esOrden && (
                    <TableCell align="right" sx={{ ...NUM, color: p.por_pagar_clp > 0 ? 'text.primary' : 'success.main' }}>
                      {clp(p.pagado_clp)}
                    </TableCell>
                  )}
                  <TableCell><ChipEtapa etapa={p.etapa} /></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Box>
      )}
      {ver && <PanelPedido slug={slug} id={ver} modulo={modulo} vista={vista} onCerrar={cerrar} />}
      {nuevo && <NuevoPedido slug={slug} tipo={tipo} modulo={modulo} onCerrar={() => setNuevo(false)} />}
    </Box>
  );
}
