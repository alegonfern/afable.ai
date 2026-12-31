import { useEffect } from 'react';
import { createPortal } from 'react-dom';
import { Box, IconButton, Typography } from '@mui/material';
import { X } from 'lucide-react';
import { MotionBox } from './Animado';

/*
 * El detalle al costado (30-12-2026). No oscurece ni bloquea la pantalla: la lista sigue viva y un
 * clic en otra fila cambia lo que se ve aquí. Se cierra con la X o con Escape. En el teléfono ocupa
 * toda la pantalla.
 */
export default function PanelDetalle({ titulo, extra, onCerrar, pie, children }) {
  useEffect(() => {
    const tecla = (e) => {
      // Si hay un diálogo, un menú o el chat encima, el Escape es de ellos.
      if (e.key === 'Escape' && !e.defaultPrevented && !document.querySelector('.MuiModal-root')) onCerrar();
    };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, [onCerrar]);
  return createPortal(
    <MotionBox component="aside" aria-label={titulo || 'Detalle'} initial={{ x: 40, opacity: 0 }} animate={{ x: 0, opacity: 1 }}
      transition={{ duration: 0.22, ease: [0.2, 0.8, 0.2, 1] }}
      sx={{
        // Sobre la burbuja de soporte y la barra superior; bajo el chat y los diálogos.
        position: 'fixed', zIndex: (t) => t.zIndex.drawer + 5, top: { xs: 0, sm: 10 }, right: { xs: 0, sm: 10 }, bottom: { xs: 0, sm: 10 },
        width: { xs: '100%', sm: 430 }, bgcolor: 'background.paper', color: 'text.primary', borderRadius: { xs: 0, sm: '16px' },
        border: { xs: 'none', sm: '1px solid' }, borderColor: { sm: 'divider' }, boxShadow: '0 16px 48px rgba(0,0,0,0.16)',
        display: 'flex', flexDirection: 'column', overflow: 'hidden',
      }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2.5, py: 1.5, borderBottom: '1px solid', borderColor: 'divider' }}>
        <Typography component="h2" sx={{ fontFamily: 'var(--af-titulos)', fontWeight: 600, fontSize: '1.1rem' }} noWrap>{titulo}</Typography>
        {extra}
        <Box sx={{ flex: 1 }} />
        <IconButton size="small" onClick={onCerrar} aria-label="Cerrar"><X size={16} /></IconButton>
      </Box>
      <Box sx={{ flex: 1, overflow: 'auto', px: 2.5, py: 2.25 }}>{children}</Box>
      {pie && <Box sx={{ display: 'flex', gap: 1, px: 2.5, py: 1.5, borderTop: '1px solid', borderColor: 'divider' }}>{pie}</Box>}
    </MotionBox>,
    document.body,
  );
}

export function DatoPanel({ nombre, children }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 2, py: 0.6, fontSize: '0.86rem' }}>
      <Typography sx={{ fontSize: 'inherit', color: 'text.secondary' }}>{nombre}</Typography>
      <Box sx={{ textAlign: 'right' }}>{children}</Box>
    </Box>
  );
}

export function TituloPanel({ children }) {
  return <Typography sx={{ fontWeight: 600, fontSize: '0.92rem', mt: 3, mb: 1 }}>{children}</Typography>;
}
