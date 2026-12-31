import { Box, Typography } from '@mui/material';
import { Banknote, Check, FileText, Mail, Plus, Truck } from 'lucide-react';

/* Lo que pasó con el documento, con fecha y hora. Lo que hizo Afable solo lleva su signo. */
const ICONOS = { creado: Plus, enviado: Mail, confirmado: Check, entrega: Truck, factura: FileText, pago: Banknote };
const cuando = (iso) => new Date(iso).toLocaleString('es-CL', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }).replace(',', ' ·');

const Asterisco = () => (
  <svg width="15" height="15" viewBox="-10 -10 20 20" fill="currentColor" aria-hidden="true">
    {[0, 45, 90, 135].map((g) => <rect key={g} x="-1.6" y="-9.5" width="3.2" height="19" transform={`rotate(${g})`} />)}
  </svg>
);

export default function Historial({ hechos }) {
  return (
    <Box component="ol" sx={{ listStyle: 'none', m: 0, p: 0 }}>
      {hechos.map((h, i) => {
        const Icono = ICONOS[h.tipo] || Check;
        const quien = h.afable ? 'Afable' : h.quien;
        return (
          <Box component="li" key={`${h.cuando}-${i}`} sx={{ display: 'flex', gap: 1.5, position: 'relative', pb: i < hechos.length - 1 ? 2 : 0 }}>
            {i < hechos.length - 1 && <Box sx={{ position: 'absolute', left: 13.5, top: 28, bottom: 0, width: '1px', bgcolor: 'divider' }} />}
            <Box sx={{ width: 28, height: 28, borderRadius: '8px', flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', bgcolor: 'background.paper', color: 'text.primary', boxShadow: 'var(--af-sombra)' }}>
              {h.afable ? <Asterisco /> : <Icono size={14} />}
            </Box>
            <Box sx={{ minWidth: 0, pt: 0.25 }}>
              <Typography sx={{ fontSize: '0.86rem', lineHeight: 1.4 }}>{h.texto}</Typography>
              <Typography sx={{ fontSize: '0.76rem', color: 'text.secondary' }}>{quien ? `${quien} · ` : ''}{cuando(h.cuando)}</Typography>
            </Box>
          </Box>
        );
      })}
    </Box>
  );
}
