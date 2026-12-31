import { useState } from 'react';
import { Button, Typography } from '@mui/material';
import { toast } from 'react-toastify';
import PanelDetalle, { DatoPanel } from '../../components/PanelDetalle';
import { api } from '../../services/api';

const ddmm = (iso) => iso.split('-').reverse().join('-');
export const plazo = (dias) => (dias > 0 ? `${dias} de atraso` : dias === 0 ? 'vence hoy' : `en ${-dias} días`);

/* Una factura por cobrar o por pagar, al costado (30-12-2026). */
export default function PanelDocumento({ slug, doc, tipo, esEditor, onCerrar, onHecho }) {
  const [guardando, setGuardando] = useState(false);
  const cobrar = tipo === 'cobrar';
  const marcar = async () => {
    setGuardando(true);
    try {
      await api.finanzas.actualizarDocumento(slug, doc.id, { pagado: true });
      toast.success(cobrar ? 'Marcada como cobrada.' : 'Marcada como pagada.');
      onHecho();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'No se pudo.');
      setGuardando(false);
    }
  };
  return (
    <PanelDetalle titulo={`${doc.tipo_nombre} ${doc.folio}`} onCerrar={onCerrar}
      pie={esEditor && <Button variant="contained" fullWidth disabled={guardando} onClick={marcar}>{cobrar ? 'Marcar cobrada' : 'Marcar pagada'}</Button>}>
      <Typography sx={{ fontSize: '0.9rem', color: 'text.secondary' }}>{doc.razon_social}</Typography>
      <Typography sx={{ fontFamily: 'var(--af-titulos)', fontWeight: 600, fontSize: '2.1rem', lineHeight: 1.2, mb: 2, fontVariantNumeric: 'tabular-nums' }}>
        ${Math.round(doc.monto).toLocaleString('es-CL')}
      </Typography>
      {doc.abonado > 0 && (
        <>
          <DatoPanel nombre="Total de la factura">${Math.round(doc.monto + doc.abonado).toLocaleString('es-CL')}</DatoPanel>
          <DatoPanel nombre={cobrar ? 'Cobrado' : 'Pagado'}>${Math.round(doc.abonado).toLocaleString('es-CL')}</DatoPanel>
        </>
      )}
      <DatoPanel nombre={cobrar ? 'RUT del cliente' : 'RUT del proveedor'}>{doc.rut}</DatoPanel>
      <DatoPanel nombre="Emisión">{ddmm(doc.emision)}</DatoPanel>
      <DatoPanel nombre="Vence">{ddmm(doc.vence)}</DatoPanel>
      <DatoPanel nombre="Plazo"><Typography component="span" sx={{ fontSize: 'inherit', color: doc.dias > 0 ? 'error.main' : 'inherit' }}>{plazo(doc.dias)}</Typography></DatoPanel>
    </PanelDetalle>
  );
}
