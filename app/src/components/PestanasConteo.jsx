import { Box } from '@mui/material';

/* Pestañas con su número sobre una tabla (30-12-2026). `opciones`: [clave, texto, cuántos];
   `tope`: la lista vino cortada, así que el número es «al menos». */
export default function PestanasConteo({ opciones, valor, onChange, tope = false, etiqueta = 'Filtrar' }) {
  return (
    <Box role="group" aria-label={etiqueta} sx={{ display: 'flex', gap: 0.5, overflowX: 'auto', maxWidth: '100%', p: 0.5, borderRadius: '12px', bgcolor: 'action.hover', scrollbarWidth: 'none' }}>
      {opciones.map(([clave, texto, cuantos]) => {
        const activa = valor === clave;
        return (
          <Box component="button" type="button" key={clave} aria-pressed={activa} onClick={() => onChange(clave)} sx={{
            display: 'flex', alignItems: 'center', gap: 0.75, px: 1.25, py: 0.6, border: 0, borderRadius: '8px', cursor: 'pointer', flexShrink: 0,
            font: 'inherit', fontSize: '0.84rem', fontWeight: 500, whiteSpace: 'nowrap',
            color: activa ? 'text.primary' : 'text.secondary', bgcolor: activa ? 'background.paper' : 'transparent',
            boxShadow: activa ? 'var(--af-sombra)' : 'none', transition: 'color .15s, background-color .15s', '&:hover': { color: 'text.primary' },
            '&:focus-visible': { outline: '2px solid var(--af-acento)', outlineOffset: 1 },
          }}>
            {texto}
            {cuantos != null && (
              <Box component="span" sx={{ minWidth: 20, px: 0.6, borderRadius: '6px', fontSize: '0.74rem', lineHeight: '18px', textAlign: 'center', fontVariantNumeric: 'tabular-nums', color: 'text.secondary', bgcolor: 'action.selected' }}>
                {cuantos}{tope ? '+' : ''}
              </Box>
            )}
          </Box>
        );
      })}
    </Box>
  );
}
