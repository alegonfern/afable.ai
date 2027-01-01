import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Box, Button, CircularProgress, MenuItem, TextField, Typography } from '@mui/material';
import { Download } from 'lucide-react';
import { toast } from 'react-toastify';
import { api } from '../../services/api';
import { useWorkspace } from '../../context/WorkspaceContext';
import { descargar } from '../comercial/comun';
import { Logo } from './General';
import { BotonGuardar, Cargando, Pagina, Tarjeta, campoSx } from './piezas';

/*
 * Configuración › Documentos (31-12-2026): con qué imagen salen los documentos que la empresa
 * imprime o envía. El logo, el diseño, los colores, la letra, el papel, el encabezado y el pie, con
 * la vista previa de cada documento al lado. Lo que se cambia se ve al instante y se guarda junto.
 */

const NEGRO = '#1f2328';
const HEX = /^#[0-9a-fA-F]{6}$/;

/* La miniatura de cada diseño, con los colores elegidos. */
function Miniatura({ plantilla, a, b }) {
  const tenue = `color-mix(in srgb, ${b} 12%, #fff)`;
  const barra = (ancho, color = '#d5d9df', alto = 3) => <Box sx={{ width: ancho, height: alto, borderRadius: '1px', bgcolor: color }} />;
  const destacada = plantilla === 'destacada';
  const enmarcada = plantilla === 'enmarcada';
  const franjas = plantilla === 'franjas';
  return (
    <Box aria-hidden sx={{ position: 'relative', width: '100%', aspectRatio: '1 / 1.15', bgcolor: '#fff', borderRadius: '5px', overflow: 'hidden',
      border: '1px solid rgba(0,0,0,.1)', p: '14% 10% 8%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: '7%' }}>
      {destacada && <Box sx={{ position: 'absolute', inset: '0 0 auto 0', height: 5, bgcolor: a }} />}
      {franjas && <Box sx={{ position: 'absolute', inset: '0 0 auto 0', height: 3, background: `linear-gradient(90deg, ${a} 70%, ${b} 70%)` }} />}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pb: '4%', borderBottom: plantilla === 'clara' ? `1px solid ${a}` : 0 }}>
        <Box sx={{ width: 12, height: 12, borderRadius: '3px', bgcolor: a }} />
        <Box sx={destacada ? { bgcolor: a, p: '4px 5px' } : {}}>{barra(24, destacada ? '#ffffffcc' : a, 4)}</Box>
      </Box>
      <Box sx={{ display: 'grid', gap: '3px', ...(enmarcada && { border: `1px solid ${a}`, p: '3px' }), ...(franjas && { borderLeft: `2px solid ${a}`, bgcolor: tenue, p: '3px' }) }}>
        {barra('60%')}{barra('42%')}
      </Box>
      <Box sx={{ ...(enmarcada && { border: `1px solid ${a}` }) }}>
        <Box sx={{ height: 7, bgcolor: destacada ? a : enmarcada ? tenue : 'transparent', borderBottom: `1px solid ${a}` }} />
        {[0, 1, 2].map((i) => (
          <Box key={i} sx={{ height: 8, bgcolor: franjas && i % 2 === 0 ? tenue : 'transparent', borderBottom: '1px solid #eceef1' }} />
        ))}
      </Box>
      <Box sx={{ alignSelf: 'flex-end', width: '42%', height: 7, bgcolor: destacada ? a : franjas || enmarcada ? tenue : 'transparent', borderTop: `1px solid ${a}` }} />
    </Box>
  );
}

/* Un color: vacío es "el del logo". Se elige de los del logo, con el selector o escribiéndolo. */
function CampoColor({ rotulo, valor, automatico, delLogo, disabled, onCambio }) {
  const [texto, setTexto] = useState(valor);
  useEffect(() => setTexto(valor), [valor]);
  const actual = HEX.test(valor) ? valor : automatico;
  return (
    <Box>
      <Typography sx={{ fontSize: '0.82rem', fontWeight: 500, mb: 0.75 }}>{rotulo}</Typography>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
        <Box component="input" type="color" value={actual} disabled={disabled} aria-label={rotulo} onChange={(e) => onCambio(e.target.value)}
          sx={{ width: 40, height: 38, p: '3px', border: '1px solid', borderColor: 'divider', borderRadius: '8px', bgcolor: 'background.paper', cursor: disabled ? 'default' : 'pointer' }} />
        <TextField value={texto} placeholder={automatico} disabled={disabled} size="small" sx={{ ...campoSx, width: 112 }}
          inputProps={{ 'aria-label': `${rotulo}, código`, maxLength: 7 }} error={Boolean(texto) && !HEX.test(texto)}
          onChange={(e) => { const v = e.target.value.trim(); setTexto(v); if (!v || HEX.test(v)) onCambio(v); }} />
        {delLogo.map((c) => (
          <Box key={c} component="button" type="button" disabled={disabled} onClick={() => onCambio(c)} aria-label={`Usar ${c}, del logo`} title="Color del logo"
            sx={{ width: 24, height: 24, p: 0, borderRadius: '50%', bgcolor: c, cursor: 'pointer', border: '2px solid', borderColor: 'background.paper',
              boxShadow: actual.toLowerCase() === c ? '0 0 0 2px var(--af-acento)' : '0 0 0 1px rgba(128,128,128,.4)' }} />
        ))}
      </Box>
    </Box>
  );
}

function VistaPrevia({ slug, tipos, estilo, version }) {
  const [tipo, setTipo] = useState('cotizacion');
  const [imagen, setImagen] = useState('');
  const [cargando, setCargando] = useState(true);
  const [fallo, setFallo] = useState(false);
  const url = useRef('');
  const consulta = useMemo(() => ({ tipo, ...estilo }), [tipo, estilo]);

  // Espera a que se deje de escribir, y si llega tarde una respuesta vieja, no la muestra.
  useEffect(() => {
    let vigente = true;
    setCargando(true);
    const t = setTimeout(async () => {
      try {
        const { data } = await api.documentos.ejemplo(slug, consulta);
        if (!vigente) return;
        const nueva = URL.createObjectURL(data);
        URL.revokeObjectURL(url.current);
        url.current = nueva;
        setImagen(nueva); setFallo(false);
      } catch { if (vigente) setFallo(true); } finally { if (vigente) setCargando(false); }
    }, 350);
    return () => { vigente = false; clearTimeout(t); };
  }, [slug, consulta, version]);
  useEffect(() => () => URL.revokeObjectURL(url.current), []);

  const nombre = tipos.find((t) => t.valor === tipo)?.nombre;
  return (
    <Tarjeta titulo="Vista previa" descripcion="Con los datos de su empresa y un cliente inventado."
      pie="La marca EJEMPLO sale solo aquí."
      accion={<Button size="small" variant="outlined" startIcon={<Download size={14} />}
        onClick={() => descargar(api.documentos.ejemplo(slug, { ...consulta, formato: 'pdf' }), `Ejemplo - ${nombre}.pdf`)}
        sx={{ borderRadius: '8px', textTransform: 'none', fontWeight: 600, flexShrink: 0 }}>Descargar PDF</Button>}>
      <TextField select fullWidth label="Documento" value={tipo} onChange={(e) => setTipo(e.target.value)} size="small" sx={{ ...campoSx, mb: 2 }}>
        {tipos.map((t) => <MenuItem key={t.valor} value={t.valor} sx={{ fontSize: '0.875rem' }}>{t.nombre}</MenuItem>)}
      </TextField>
      <Box sx={{ position: 'relative', bgcolor: '#fff', border: '1px solid', borderColor: 'divider', borderRadius: '8px', overflow: 'hidden',
        aspectRatio: estilo.papel === 'a4' ? '210 / 297' : '216 / 279' }}>
        {imagen && <Box component="img" src={imagen} alt={`Ejemplo de ${nombre}`} sx={{ width: '100%', display: 'block', opacity: cargando ? 0.55 : 1, transition: 'opacity .15s' }} />}
        {cargando && <Box sx={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', color: NEGRO }}><CircularProgress size={22} color="inherit" /></Box>}
        {fallo && !cargando && (
          <Typography role="alert" sx={{ position: 'absolute', inset: 'auto 0 0 0', p: 1.5, bgcolor: '#fff', color: '#b45309', fontSize: '0.82rem' }}>
            No se pudo actualizar la vista previa.
          </Typography>
        )}
      </Box>
    </Tarjeta>
  );
}

export default function Documentos() {
  const { workspace, slug, esAdmin, recargar } = useWorkspace();
  const [datos, setDatos] = useState(null);
  const [form, setForm] = useState(null);
  const [error, setError] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [version, setVersion] = useState(0);

  const cargar = useCallback(async (conservar = false) => {
    try {
      const { data } = await api.documentos.estilo(slug);
      setDatos(data);
      setForm((f) => (conservar && f ? f : data.estilo));
      setError(false);
    } catch { setError(true); }
  }, [slug]);
  useEffect(() => { cargar(); }, [cargar]);

  // Al cambiar el logo cambian sus colores; lo que se estaba editando se conserva.
  const alCambiarLogo = async () => { await recargar(); await cargar(true); setVersion((v) => v + 1); };

  const marco = (contenido) => (
    <Pagina titulo="Documentos" ancho={1180}
      descripcion="La imagen de su empresa en todo lo que imprime o envía: cotizaciones, órdenes, facturas, notas, guías y documentos de Archivos.">
      {contenido}
    </Pagina>
  );
  if (error) {
    return marco(<Tarjeta descripcion="No se pudo cargar el diseño de los documentos."
      accion={<Button size="small" onClick={() => cargar()}>Reintentar</Button>} />);
  }
  if (!form || !datos) return marco(<Cargando />);

  const cambios = Object.keys(form).filter((k) => form[k] !== datos.estilo[k]);
  const poner = (k) => (v) => setForm((f) => ({ ...f, [k]: v }));
  const [logo1, ...resto] = datos.colores_logo;
  const autoPrincipal = logo1 || NEGRO;
  const principal = form.color_principal || autoPrincipal;
  const autoSecundario = (form.color_principal ? datos.colores_logo : resto).find((c) => c !== principal) || principal;
  const secundario = form.color_secundario || autoSecundario;

  const guardar = async () => {
    setGuardando(true);
    try {
      const { data } = await api.documentos.guardarEstilo(slug, Object.fromEntries(cambios.map((k) => [k, form[k]])));
      setDatos(data); setForm(data.estilo);
      toast.success('Diseño guardado. Sus documentos ya salen así.');
    } catch (e) {
      const d = e.response?.data || {};
      toast.error(d.detail || Object.values(d)[0]?.[0] || 'No se pudo guardar.');
    } finally { setGuardando(false); }
  };

  return marco(
    <Box sx={{ display: 'grid', gap: 2.5, alignItems: 'start', gridTemplateColumns: { xs: 'minmax(0, 1fr)', lg: 'minmax(0, 1fr) minmax(0, 440px)' } }}>
      <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: 'minmax(0, 1fr)' }}>
        <Logo empresa={workspace} esAdmin={esAdmin} recargar={alCambiarLogo} />
        <Tarjeta titulo="Diseño" descripcion="Los colores se toman del logo; si quiere otros, elíjalos aquí."
          pie={esAdmin ? 'En facturas, notas y guías, el recuadro rojo y el timbre no cambian: los fija el SII.' : 'Solo un administrador de la empresa puede cambiar esto.'}
          accion={esAdmin && <BotonGuardar guardando={guardando} cambios={cambios.length > 0} onClick={guardar} />}>
          <Box role="radiogroup" aria-label="Diseño" sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: { xs: 'repeat(2, 1fr)', sm: 'repeat(4, 1fr)' }, mb: 3 }}>
            {datos.plantillas.map((p) => {
              const elegida = form.plantilla === p.valor;
              return (
                <Box key={p.valor} component="button" type="button" role="radio" aria-checked={elegida} disabled={!esAdmin} onClick={() => poner('plantilla')(p.valor)}
                  sx={{ p: 1, borderRadius: '10px', cursor: esAdmin ? 'pointer' : 'default', fontFamily: 'inherit', color: 'text.primary', textAlign: 'center', bgcolor: elegida ? 'action.selected' : 'transparent',
                    border: '1px solid', borderColor: elegida ? 'var(--af-acento)' : 'divider', boxShadow: elegida ? '0 0 0 1px var(--af-acento)' : 'none' }}>
                  <Miniatura plantilla={p.valor} a={principal} b={secundario} />
                  <Box sx={{ fontSize: '0.8rem', fontWeight: elegida ? 600 : 500, mt: 0.9 }}>{p.nombre}</Box>
                </Box>
              );
            })}
          </Box>
          <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' } }}>
            <CampoColor rotulo="Color principal" valor={form.color_principal} automatico={autoPrincipal} delLogo={datos.colores_logo} disabled={!esAdmin} onCambio={poner('color_principal')} />
            <CampoColor rotulo="Color secundario" valor={form.color_secundario} automatico={autoSecundario} delLogo={datos.colores_logo} disabled={!esAdmin} onCambio={poner('color_secundario')} />
            {esAdmin && (form.color_principal || form.color_secundario) && (
              <Button size="small" onClick={() => setForm((f) => ({ ...f, color_principal: '', color_secundario: '' }))}
                sx={{ gridColumn: '1 / -1', justifySelf: 'start', textTransform: 'none', fontWeight: 600, borderRadius: '8px', color: 'text.secondary', mt: -1 }}>
                {logo1 ? 'Volver a los colores del logo' : 'Volver al negro'}
              </Button>
            )}
            <TextField select label="Letra" value={form.letra} disabled={!esAdmin} onChange={(e) => poner('letra')(e.target.value)} size="small" sx={campoSx}>
              {datos.letras.map((l) => <MenuItem key={l.valor} value={l.valor} sx={{ fontSize: '0.875rem' }}>{l.nombre}</MenuItem>)}
            </TextField>
            <TextField select label="Papel" value={form.papel} disabled={!esAdmin} onChange={(e) => poner('papel')(e.target.value)} size="small" sx={campoSx}>
              {datos.papeles.map((l) => <MenuItem key={l.valor} value={l.valor} sx={{ fontSize: '0.875rem' }}>{l.nombre}</MenuItem>)}
            </TextField>
            <TextField label="Encabezado (opcional)" value={form.encabezado} disabled={!esAdmin} onChange={(e) => poner('encabezado')(e.target.value)} size="small"
              placeholder="Una frase bajo el nombre de la empresa" inputProps={{ maxLength: 160 }} sx={{ ...campoSx, gridColumn: '1 / -1' }} />
            <TextField label="Pie de página (opcional)" value={form.pie} disabled={!esAdmin} onChange={(e) => poner('pie')(e.target.value)} size="small" multiline minRows={2}
              placeholder="Teléfono, sitio web o datos para transferir" inputProps={{ maxLength: 300 }} sx={{ ...campoSx, gridColumn: '1 / -1' }} />
          </Box>
        </Tarjeta>
      </Box>
      <Box sx={{ position: { lg: 'sticky' }, top: 0 }}>
        <VistaPrevia slug={slug} tipos={datos.tipos} estilo={form} version={version} />
      </Box>
    </Box>,
  );
}
