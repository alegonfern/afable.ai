import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Box, Button, CircularProgress, LinearProgress, Typography } from '@mui/material';
import { Download, Maximize2 } from 'lucide-react';
import { api } from '../../services/api';
import PanelDetalle, { DatoPanel, TituloPanel } from '../../components/PanelDetalle';
import { usePantalla } from '../../layout/Dashboard/PanelLateral';
import Historial from './Historial';
import { ChipEtapa, NUM, cant, clp, descargar, dinero, fecha } from './comun';

/* Una cotización u orden al costado de la lista (30-12-2026): para mirarla sin perder el lugar.
   Lo que la cambia (confirmar, entregar, cobrar) sigue en la ficha completa. */
export default function PanelPedido({ slug, id, modulo, vista, onCerrar }) {
  const navigate = useNavigate();
  const [p, setP] = useState(null);
  useEffect(() => {
    let vigente = true;
    setP(null);
    api.comercial.pedido(slug, id).then(({ data }) => { if (vigente) setP(data); })
      .catch(() => { if (vigente) setP(false); });
    return () => { vigente = false; };
  }, [slug, id]);
  usePantalla(p ? `${p.numero} (${p.etapa}, ${p.contacto_nombre})` : '');

  const venta = p?.tipo === 'venta';
  const esOrden = p?.estado === 'confirmado';
  const pie = p && (
    <>
      <Button variant="outlined" startIcon={<Download size={14} />} onClick={() => descargar(api.comercial.pdf(slug, p.id), `${p.numero}.pdf`)}>PDF</Button>
      <Button variant="contained" startIcon={<Maximize2 size={14} />} sx={{ flex: 1 }}
        onClick={() => navigate(`/app/${modulo}/${vista}/${p.id}`)}>Abrir ficha completa</Button>
    </>
  );
  return (
    <PanelDetalle titulo={p ? p.numero : ''} extra={p && <ChipEtapa etapa={p.etapa} />} onCerrar={onCerrar} pie={pie}>
      {p === null && <CircularProgress size={20} sx={{ display: 'block', mx: 'auto', mt: 6 }} />}
      {p === false && <Typography sx={{ color: 'text.secondary' }}>No existe o no tiene acceso.</Typography>}
      {p && (
        <>
          <Typography sx={{ fontSize: '0.9rem', color: 'text.secondary' }}>{p.contacto_nombre}</Typography>
          <Typography sx={{ fontFamily: 'var(--af-titulos)', fontWeight: 600, fontSize: '2.1rem', lineHeight: 1.2, ...NUM }}>{dinero(p.total, p.moneda)}</Typography>
          {p.moneda !== 'CLP' && <Typography sx={{ fontSize: '0.82rem', color: 'text.secondary' }}>{clp(p.total_clp)}</Typography>}

          {p.diferencias.length > 0 && (
            <Typography sx={{ fontSize: '0.84rem', color: 'warning.main', mt: 1 }}>{p.diferencias.join(' ')}</Typography>
          )}

          <Box sx={{ mt: 2 }}>
            <DatoPanel nombre="Fecha">{fecha(p.fecha)}</DatoPanel>
            {!esOrden && p.valida_hasta && <DatoPanel nombre="Válida hasta">{fecha(p.valida_hasta)}</DatoPanel>}
            {p.fecha_compromiso && <DatoPanel nombre={venta ? 'Fecha de entrega' : 'Llegada esperada'}>{fecha(p.fecha_compromiso)}</DatoPanel>}
            {p.referencia && <DatoPanel nombre={venta ? 'OC del cliente' : 'Cotización del proveedor'}>{p.referencia}</DatoPanel>}
            {esOrden && (
              <>
                <DatoPanel nombre={venta ? 'Entregado' : 'Recibido'}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <LinearProgress variant="determinate" value={p.entregado_pct} sx={{ width: 80, height: 5, borderRadius: 3 }} />{p.entregado_pct}%
                  </Box>
                </DatoPanel>
                <DatoPanel nombre="Facturado sin IVA">{clp(p.facturado_clp)} de {clp(p.base_clp)}</DatoPanel>
                <DatoPanel nombre={venta ? 'Cobrado' : 'Pagado'}>{clp(p.pagado_clp)} de {clp(p.total_clp)}</DatoPanel>
              </>
            )}
          </Box>

          <TituloPanel>Detalle</TituloPanel>
          {p.lineas.length === 0 && <Typography sx={{ fontSize: '0.84rem', color: 'text.secondary' }}>Sin líneas todavía.</Typography>}
          {p.lineas.map((l) => (
            <Box key={l.id} sx={{ display: 'flex', gap: 2, py: 0.9, borderTop: '1px solid', borderColor: 'divider' }}>
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography sx={{ fontSize: '0.86rem' }}>{l.descripcion}</Typography>
                <Typography sx={{ fontSize: '0.78rem', color: 'text.secondary' }}>
                  {cant(l.cantidad)} {l.unidad} × {dinero(l.precio_unitario, p.moneda)}{Number(l.descuento_pct) ? ` · ${cant(l.descuento_pct)}% desc.` : ''}
                </Typography>
              </Box>
              <Typography sx={{ fontSize: '0.86rem', ...NUM }}>{dinero(l.subtotal, p.moneda)}</Typography>
            </Box>
          ))}

          {p.historial?.length > 0 && (
            <>
              <TituloPanel>Historial</TituloPanel>
              <Historial hechos={p.historial} />
            </>
          )}
        </>
      )}
    </PanelDetalle>
  );
}
