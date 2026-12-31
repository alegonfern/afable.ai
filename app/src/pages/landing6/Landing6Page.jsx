import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import {
  ArrowRight, Boxes, Calculator, Check, ChevronDown, CircleCheck, FileText, History, KeyRound, Landmark, Lock, Menu,
  MessageSquare, MousePointer2, PackageOpen, Plug, Receipt, RotateCw, Send, ShieldCheck, ShoppingCart, Sparkles, Users,
  Wallet, X, Zap,
} from 'lucide-react';
import { AgendarDemo } from '../landing2/Landing2Page';
import BienvenidaModal from '../landing2/escenas/BienvenidaModal';
import { IAS } from '../landing2/escenas/McpAnimado';
import siiLogo from '../../assets/logos/integraciones/sii.svg';
import driveLogo from '../../assets/logos/google-drive.png';
import excelLogo from '../../assets/logos/excel.webp';
import openai from '../../assets/logos/ia/openai.svg';
import claude from '../../assets/logos/ia/claude.svg';
import gemini from '../../assets/logos/ia/gemini.svg';
import copilot from '../../assets/logos/ia/copilot.svg';
import perplexity from '../../assets/logos/ia/perplexity.svg';
import fotoControl from '../../assets/landing2/ing-control.jpg';
import fotoRover from '../../assets/landing2/ing-rover.jpg';
import { Conversa, EASE, IsotipoNegro, Mapa, Signo, useGuion } from './piezas';
import './Landing6.css';

/*
 * Landing con el lenguaje visual de cal.com/es/ai (30-12-2026, pedido de Alexis), la principal: la
 * letra (Cal Sans, licencia OFL), el signo de Afable hecho de puntos, el mapa de conexiones, los paneles grises con
 * ventanas y teléfono, las preguntas en pastillas y el pie negro con el nombre gigante. Los textos son
 * los que ya usa Afable y las escenas siguen las vistas de la app (chat, Agente de Finanzas, factura).
 * No comparte estilos con las otras landings: todo cuelga de .c6.
 */

const LINKS = [
  { href: '#agentes', label: 'Agentes' },
  { href: '#facturar', label: 'Facturación' },
  { href: '#como-funciona', label: 'Cómo funciona' },
  { href: '#mcp', label: 'Tu IA' },
  { href: '#seguridad', label: 'Seguridad' },
  { href: '#preguntas', label: 'Preguntas' },
];

const I = { size: 20, strokeWidth: 1.7 };
const CONECTA = [
  { id: 'sii', nombre: 'Tu SII', icono: <img src={siiLogo} alt="" width="30" /> },
  { id: 'banco', nombre: 'Tu banco', icono: <Landmark {...I} /> },
  { id: 'excel', nombre: 'Excel', icono: <img src={excelLogo} alt="" height="22" /> },
  { id: 'drive', nombre: 'Google Drive', icono: <img src={driveLogo} alt="" height="21" /> },
  { id: 'erp', nombre: 'Tu ERP', icono: <Plug {...I} /> },
  { id: 'ia', nombre: 'Tu IA', icono: <Sparkles {...I} /> },
];
const MODULOS = [
  { id: 'ventas', nombre: 'Ventas', Icono: ShoppingCart, texto: 'Cotiza, confirma órdenes, factura y registra cobros.' },
  { id: 'compras', nombre: 'Compras', Icono: PackageOpen, texto: 'Arma solicitudes, registra facturas de proveedor y repone stock.' },
  { id: 'inventario', nombre: 'Inventario', Icono: Boxes, texto: 'Stock, movimientos, toma de inventario y bodegas.' },
  { id: 'contabilidad', nombre: 'Contabilidad', Icono: Calculator, texto: 'Carga los libros del SII, clasifica documentos y prepara el F29.' },
  { id: 'finanzas', nombre: 'Finanzas', Icono: Wallet, texto: 'Concilia el banco y te dice cuánto te deben, cuánto debes y cómo cierra el mes.' },
  { id: 'automatizaciones', nombre: 'Automatizaciones', Icono: Zap, texto: 'Cada una se ve, se pausa y se revisa en su módulo.' },
];

const PASOS = [
  { titulo: 'Conecta', texto: 'Tu SII, tu banco y, si tienes, tu ERP. En minutos, no en meses.' },
  { titulo: 'Pide', texto: 'Escribe en el chat lo que necesitas: facturar, conciliar, cobrar, preparar el F29.' },
  { titulo: 'Confirma', texto: 'Tu agente lo hace y te muestra el resultado antes de confirmar por su cuenta.' },
];

const HECHOS = [
  { Icono: Landmark, titulo: 'Cruzó la cartola de Banco de Chile', detalle: '41 movimientos conciliados', hora: '12:31' },
  { Icono: Wallet, titulo: 'Registró un cobro de OV-0142', detalle: 'Kuro Diseño · $148.750', hora: '11:48' },
  { Icono: Wallet, titulo: 'Registró un pago de OC-0087', detalle: 'Tolka Logística · $412.000', hora: '10:20' },
  { Icono: Zap, titulo: 'Avisarme los cobros vencidos', detalle: '3 facturas vencidas por $1.920.000', hora: '08:00' },
];

// Suman los $1.920.000 que se usan en el resto de la página.
const VENCIDAS = [
  ['N° 1031', 'Brava Alimentos', '$850.000', '18 días'],
  ['N° 1034', 'Kuro Diseño', '$640.000', '12 días'],
  ['N° 1038', 'Tolka Logística', '$430.000', '5 días'],
];

const SEGURIDAD = [
  { Icono: ShieldCheck, titulo: 'Tú confirmas', texto: 'Lo que factura, paga o registra te lo muestra antes. Solo corre por su cuenta lo que dejaste activado como automatización.' },
  { Icono: KeyRound, titulo: 'Tus claves, cifradas', texto: 'Las credenciales de tus conexiones y tu certificado digital se guardan cifrados, con la llave fuera de la base de datos.' },
  { Icono: Users, titulo: 'Cada persona, su rol', texto: 'El acceso se da por persona y por empresa. Quien no es miembro no ve tu información.' },
  { Icono: Lock, titulo: 'Conexión segura', texto: 'Todo lo que viaja entre tu navegador y Afable va cifrado por HTTPS.' },
];

const PREGUNTAS = [
  { p: '¿Qué hace un agente administrativo?', r: 'Las tareas administrativas: tú se las pides en un chat y confirmas antes de que algo cambie.' },
  { p: '¿Reemplaza a mi equipo?', r: 'No. Es un compañero de trabajo que hace las tareas administrativas para que tu equipo se centre en lo que genera valor.' },
  { p: '¿Tengo que dejar el sistema que uso hoy?', r: 'No. Afable se conecta a donde hoy facturas y llevas la contabilidad, y trabaja sobre eso. Si tu empresa usa SAP, Oracle u Odoo, la API conecta los agentes a ese sistema.' },
  { p: '¿Qué puedo pedirle en el chat?', r: 'Las tareas administrativas: facturar, registrar compras, conciliar el banco, revisar ventas y preparar el F29. Lo que cambia algo te pide confirmación.' },
  { p: '¿Cómo cargo mis datos del SII?', r: 'Afable te muestra paso a paso cómo bajar el Registro de Compras y Ventas y las boletas de honorarios, y los carga ahí mismo.' },
  { p: '¿Afable hace cosas sin que yo lo sepa?', r: 'Solo lo que dejaste activado como automatización. Cada una se ve, se pausa y se revisa en su módulo.' },
];

const LOGO_IA = { ChatGPT: openai, Claude: claude, Gemini: gemini, Copilot: copilot, Perplexity: perplexity };

function Marca({ size = 26 }) {
  return <span className="c6-marca"><IsotipoNegro size={size} color="currentColor" />Afable</span>;
}

function Navegacion({ oscuro }) {
  const [abierto, setAbierto] = useState(false);
  return (
    <header className={`c6-nav${oscuro ? ' is-oscuro' : ''}${abierto ? ' is-abierto' : ''}`}>
      <div className="c6-nav__fila">
        <Link to="/" aria-label="Afable, inicio"><Marca /></Link>
        <nav className="c6-nav__links" aria-label="Principal">
          {LINKS.map((l) => <a key={l.href} href={l.href} onClick={() => setAbierto(false)}>{l.label}</a>)}
          <a href="#agendar" className="c6-nav__demo" onClick={() => setAbierto(false)}>Agendar demo</a>
          <Link to="/login">Ingresar</Link>
        </nav>
        <Link to="/register" className="c6-btn c6-btn--negro c6-btn--chico">Crear cuenta</Link>
        <button type="button" className="c6-nav__menu" aria-expanded={abierto}
          aria-label={abierto ? 'Cerrar menú' : 'Abrir menú'} onClick={() => setAbierto((v) => !v)}>
          {abierto ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>
    </header>
  );
}

function Lista({ items }) {
  return <ul className="c6-lista">{items.map(({ Icono, t }) => <li key={t}><Icono size={17} strokeWidth={1.6} />{t}</li>)}</ul>;
}

function BotonConfirmar({ listo, hecho }) {
  return (
    <span className={`c6-confirmar${listo ? ' is-listo' : ''}`}>
      {listo ? <><Check size={13} strokeWidth={2.4} /> {hecho}</> : 'Confirmar'}
    </span>
  );
}

function VentanaNavegador({ ruta, titulo, children }) {
  return (
    <div className="c6-ventana">
      <div className="c6-ventana__barra" aria-hidden="true">
        <i /><i /><i /><span><Lock size={11} /> {ruta}<RotateCw size={12} /></span>
      </div>
      <div className="c6-ventana__cab" aria-hidden="true"><Signo size={15} solido /> {titulo}</div>
      {children}
    </div>
  );
}

function Telefono({ children }) {
  return (
    <div className="c6-tel">
      <div className="c6-tel__pantalla">
        <div className="c6-tel__estado" aria-hidden="true"><b>9:41</b><i /><span><u /><u /><u /><u /></span></div>
        <div className="c6-tel__cab" aria-hidden="true"><IsotipoNegro size={34} color="#242424" /><b>Afable</b></div>
        {children}
        <div className="c6-tel__raya" aria-hidden="true" />
      </div>
    </div>
  );
}

// Los tres pasos, con su dibujo a la izquierda. Se encienden por turno.
function Empieza() {
  const { ref, fase, quieto } = useGuion([300, 3900, 7500], 11300);
  const activo = Math.max(0, fase - 1);
  const entra = quieto ? {} : { initial: { opacity: 0, y: 8 }, animate: { opacity: 1, y: 0 }, exit: { opacity: 0, y: -6 }, transition: { duration: 0.35, ease: EASE } };
  return (
    <div className="c6-dos c6-dos--arriba" ref={ref}>
      <div className="c6-panel c6-panel--alto" aria-hidden="true">
        <AnimatePresence mode="wait">
          {activo === 0 && (
            <motion.div key="conecta" className="c6-escena" {...entra}>
              {CONECTA.filter((c) => ['sii', 'banco', 'erp'].includes(c.id)).map((c, i) => (
                <div key={c.id} className="c6-conexion" style={{ '--d': `${0.5 + i * 0.6}s` }}>
                  <span className="c6-ficha">{c.icono}</span><b>{c.nombre}</b><em><Check size={12} strokeWidth={2.6} /></em>
                </div>
              ))}
            </motion.div>
          )}
          {activo === 1 && (
            <motion.div key="pide" className="c6-escena c6-escena--chat" {...entra}>
              <span className="c6-yo c6-tarde" style={{ '--d': '.3s' }}>Factura el pedido 142</span>
              <span className="c6-globo c6-tarde" style={{ '--d': '1.2s' }}>Lista para revisar.</span>
              <span className="c6-adjunto c6-tarde" style={{ '--d': '1.7s' }}><FileText size={15} /> Factura N° 1044</span>
            </motion.div>
          )}
          {activo === 2 && (
            <motion.div key="confirma" className="c6-escena" {...entra}>
              <div className="c6-tarjeta c6-tarjeta--suelta">
                <div className="c6-fila"><b>Factura N° 1044</b><span>Kuro Diseño</span></div>
                <div className="c6-fila"><span>Total</span><strong>$148.750</strong></div>
                <span className="c6-confirmar c6-presiona">Confirmar</span>
                <MousePointer2 className="c6-puntero" size={22} fill="#fff" strokeWidth={1.6} />
                <span className="c6-visto"><Check size={16} strokeWidth={3} /></span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
      <div>
        <p className="c6-rotulo">Implementación</p>
        <p className="c6-cifra">El mismo día</p>
        <ol className="c6-pasos-lista">
          {PASOS.map((p, i) => (
            <li key={p.titulo} className={i === activo || quieto ? 'is-activo' : ''}>
              <span>{i + 1}</span><div><h3>{p.titulo}</h3><p>{p.texto}</p></div>
            </li>
          ))}
        </ol>
        <Link to="/register" className="c6-btn c6-btn--blanco">Crear cuenta <ArrowRight size={15} /></Link>
      </div>
    </div>
  );
}

function TuIA() {
  const [elegida, setElegida] = useState(null);
  const { ref, fase, quieto } = useGuion([0, 3200, 6400, 9600, 12800], 16000);
  const ia = IAS[elegida ?? (quieto ? 0 : Math.min(Math.max(fase - 1, 0), IAS.length - 1))];
  return (
    <div className="c6-panel c6-panel--ia" ref={ref}>
      <div className="c6-ias" aria-hidden="true">
        {['ChatGPT', 'Claude', 'Gemini'].map((n) => <span key={n} className={`c6-ficha${ia.nombre === n ? ' is-activa' : ''}`}><img src={LOGO_IA[n]} alt="" /></span>)}
        <span className="c6-ias__afable"><IsotipoNegro size={56} color="#242424" /></span>
        {['Copilot', 'Perplexity'].map((n) => <span key={n} className={`c6-ficha${ia.nombre === n ? ' is-activa' : ''}`}><img src={LOGO_IA[n]} alt="" /></span>)}
      </div>
      <div className="c6-caja">
        <div className="c6-caja__tabs" role="group" aria-label="Elegir la IA">
          {IAS.map((x, i) => (
            <button key={x.nombre} type="button" aria-pressed={x === ia} onClick={() => setElegida(i)}>
              {x === ia && <motion.i layoutId="c6-tab" transition={{ duration: quieto ? 0 : 0.3, ease: EASE }} />}<span>{x.nombre}</span>
            </button>
          ))}
        </div>
        <motion.div key={ia.nombre} className="c6-caja__cuerpo" initial={quieto ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.35 }}>
          <span className="c6-yo">{ia.pide}</span>
          <span className="c6-caja__resp"><IsotipoNegro size={20} color="#242424" />{ia.responde}</span>
        </motion.div>
      </div>
    </div>
  );
}

function Pregunta({ p, r }) {
  const [abierta, setAbierta] = useState(false);
  return (
    <div className={`c6-pregunta${abierta ? ' is-abierta' : ''}`}>
      <h3><button type="button" aria-expanded={abierta} onClick={() => setAbierta((v) => !v)}>{p}<i><ChevronDown size={16} /></i></button></h3>
      <div className="c6-pregunta__r" inert={abierta ? undefined : ''}><div><p>{r}</p></div></div>
    </div>
  );
}

/* El cierre: el asterisco asoma desde abajo, gira con la página y respira. */
function SignoPie() {
  const medir = () => Math.round(Math.min(1600, Math.max(620, window.innerWidth * 1.08)));
  const [size, setSize] = useState(medir);
  useEffect(() => {
    const ajustar = () => setSize(medir());
    window.addEventListener('resize', ajustar);
    return () => window.removeEventListener('resize', ajustar);
  }, []);
  return (
    <div className="c6-pie__signo" aria-hidden="true" style={{ height: size * 0.42 }}>
      <Signo size={size} forma="luz" conScroll respira vuelta={3200} />
    </div>
  );
}

export default function Landing6Page() {
  const pie = useRef(null);
  const [enPie, setEnPie] = useState(false);
  const [botonEnPie, setBotonEnPie] = useState(false);
  const [activo, setActivo] = useState(null);
  const quieto = useReducedMotion();

  // El menú y el botón flotante se invierten sobre el pie negro.
  useEffect(() => {
    const mirar = () => {
      const { top } = pie.current.getBoundingClientRect();
      setEnPie(top < 0);
      setBotonEnPie(top < window.innerHeight - 100);
    };
    mirar();
    window.addEventListener('scroll', mirar, { passive: true });
    return () => window.removeEventListener('scroll', mirar);
  }, []);

  const sube = (retraso = 0) => (quieto ? {} : {
    initial: { opacity: 0, y: 24 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.7, ease: EASE, delay: retraso },
  });

  return (
    <>
    {/* Fuera de .c6: sus estilos de botón le quitarían el fondo a los del video. */}
    <BienvenidaModal />
    <div className="c6">
      <Navegacion oscuro={enPie} />

      <main>
        <section className="c6-hero">
          <motion.div {...sube()} className="c6-hero__signo"><Signo size={300} forma="red" /></motion.div>
          <motion.span className="c6-chapa" {...sube(0.08)}>Afable</motion.span>
          <motion.h1 {...sube(0.14)}>Agentes de backoffice para empresas.</motion.h1>
          <motion.p {...sube(0.2)}>Un ERP simple y agéntico. Automatiza y realiza toda la operación de tu empresa desde un chat.</motion.p>
          <motion.div className="c6-botones" {...sube(0.26)}>
            <Link to="/register" className="c6-btn c6-btn--negro">Probar la plataforma</Link>
            <Link to="/demo" className="c6-btn c6-btn--blanco">Ingresar en modo demo</Link>
            <a href="#agendar" className="c6-btn c6-btn--blanco">Agendar una demo</a>
          </motion.div>
        </section>

        <section className="c6-seccion c6-seccion--mapa" id="agentes">
          <h2>Libera tiempo del equipo para que se centre en lo que da valor.</h2>
          <p className="c6-texto">Las empresas emergentes tienen que preocuparse por muchas tareas administrativas que se comen el tiempo, además de vender: miles de burocracia y responsabilidades.</p>
          <p className="c6-texto">Un especialista en cada área: Ventas, Compras, Contabilidad y Finanzas. Le pides que gestione las cosas por ti.</p>
          <div className="c6-panel c6-panel--mapa">
            <Mapa izquierda={CONECTA} tituloIzq="Conecta" tituloDer="Agentes" activo={activo} onActivo={setActivo}
              derecha={MODULOS.map(({ Icono, ...m }) => ({ ...m, icono: <Icono {...I} /> }))} />
            <ul className="c6-modulos">
              {MODULOS.map(({ id, nombre, Icono, texto }) => (
                <li key={id} onMouseEnter={() => setActivo(id)} onMouseLeave={() => setActivo(null)}>
                  <span className="c6-ficha c6-ficha--chica"><Icono size={16} strokeWidth={1.7} /></span>
                  <div><h3>{nombre}</h3><p>{texto}</p></div>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="c6-seccion c6-dos" id="companero">
          <div>
            <h2>Un compañero de trabajo para tu equipo.</h2>
            <p className="c6-texto">Como un compañero de trabajo increíble que ayuda al personal.</p>
            <Lista items={[
              { Icono: CircleCheck, t: 'Hace las tareas administrativas' },
              { Icono: ShieldCheck, t: 'Te pide confirmar lo importante' },
              { Icono: History, t: 'Te muestra lo que hizo hoy' },
            ]} />
            <Link to="/register" className="c6-btn c6-btn--blanco c6-btn--chico">Probar la plataforma <ArrowRight size={15} /></Link>
          </div>
          <div className="c6-panel c6-panel--ventana">
            <VentanaNavegador ruta="afable.ai/app/finanzas" titulo="Agente de Finanzas">
              <Conversa
                etiqueta="Ejemplo: se le pide al Agente de Finanzas conciliar el banco; cruza 46 movimientos y pide confirmar los 41 que calzan."
                pedido="Concilia el banco de octubre." trabajando="Cruzando el banco con tus facturas…" hecho="Cruzó 46 movimientos"
                entrada="Pregúntale al Agente de Finanzas…"
                respuesta={<>Crucé los 46 movimientos de la cartola de octubre del Banco de Chile. 41 calzan con tus facturas y 5 necesitan tu revisión.</>}
                tarjeta={(ok) => (
                  <div className="c6-tarjeta">
                    <div className="c6-fila"><b>Conciliar 41 movimientos</b><strong>$12.480.300</strong></div>
                    <div className="c6-fila"><span>5 por revisar</span><span>$1.036.900</span></div>
                    <div className="c6-fila c6-fila--botones"><BotonConfirmar listo={ok} hecho="Conciliados" /><span className="c6-revisar">Revisar los 5</span></div>
                  </div>
                )} />
            </VentanaNavegador>
          </div>
        </section>

        <section className="c6-seccion c6-dos c6-dos--invertida" id="facturar">
          <div>
            <h2>Factura desde el chat.</h2>
            <p className="c6-texto">Pídelo como se lo dirías a alguien, o pide facturar un pedido de venta. Afable emite la factura electrónica y la deja registrada en Ventas.</p>
            <Lista items={[
              { Icono: MessageSquare, t: 'Lo pides en un chat' },
              { Icono: Send, t: 'Afable emite la factura electrónica' },
              { Icono: Receipt, t: 'Queda registrada en Ventas' },
            ]} />
            <Link to="/register" className="c6-btn c6-btn--blanco c6-btn--chico">Probar la plataforma <ArrowRight size={15} /></Link>
          </div>
          <div className="c6-panel c6-panel--tel">
            <Telefono>
              <Conversa
                etiqueta="Ejemplo: se le pide a Afable facturar 12 sillas y 2 escritorios; arma la factura, la emite y queda registrada en Ventas."
                pedido="Factura a Kuro Diseño 12 sillas a $45.000 y 2 escritorios a $180.000" trabajando="Armando la factura…" hecho="Factura armada"
                entrada="Pídele algo a Afable…" respuesta="Listo. Armé la factura:"
                tarjeta={(ok) => (
                  <div className="c6-tarjeta">
                    <div className="c6-fila"><b>Kuro Diseño SpA</b></div>
                    <div className="c6-fila"><span>12 sillas</span><span>$540.000</span></div>
                    <div className="c6-fila"><span>2 escritorios</span><span>$360.000</span></div>
                    <div className="c6-fila"><span>IVA 19%</span><span>$171.000</span></div>
                    <div className="c6-fila"><b>Total</b><strong>$1.071.000</strong></div>
                    <BotonConfirmar listo={ok} hecho="Emitida · Folio 1044" />
                  </div>
                )} />
            </Telefono>
          </div>
        </section>

        <section className="c6-seccion" id="como-funciona">
          <div className="c6-cabeza">
            <h2>Empieza hoy, sin implementación.</h2>
            <p className="c6-texto">Sin sistemas complejos y sin licencias caras.</p>
          </div>
          <Empieza />
        </section>

        <section className="c6-seccion c6-dos c6-dos--nota">
          <div>
            <h2>El desorden administrativo no deja crecer a tu empresa.</h2>
            <p className="c6-texto">Afable te libera tiempo y te ayuda a crecer.</p>
            <a href="#agendar" className="c6-btn c6-btn--blanco c6-btn--chico">Agendar una demo <ArrowRight size={15} /></a>
          </div>
          <div className="c6-hoy">
            <div className="c6-hoy__cab"><h3>Lo que hizo hoy</h3><span><i /> En vivo</span></div>
            {HECHOS.map(({ Icono, titulo, detalle, hora }, i) => (
              <motion.div key={titulo} className="c6-hecho" initial={quieto ? false : { opacity: 0, y: -8 }}
                whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.6 }}
                transition={{ duration: 0.45, ease: EASE, delay: 0.14 * (HECHOS.length - i) }}>
                <Icono size={16} strokeWidth={1.7} /><div><b>{titulo}</b><span>{detalle}</span></div><time>{hora}</time>
              </motion.div>
            ))}
          </div>
        </section>

        <section className="c6-seccion c6-dos" id="mcp">
          <div>
            <h2>Gestiona tu empresa desde tu IA.</h2>
            <p className="c6-texto">Conecta Afable por MCP a la IA que ya usas: ChatGPT, Claude, Gemini, Copilot o Perplexity. Pídele que facture, concilie o te diga cuánto te deben, con los datos reales de tu empresa.</p>
            <a href="#agendar" className="c6-btn c6-btn--blanco c6-btn--chico">Agendar una reunión <ArrowRight size={15} /></a>
          </div>
          <TuIA />
        </section>

        <section className="c6-seccion c6-dos c6-dos--invertida">
          <div>
            <h2>Lo preguntas y lo ves al instante.</h2>
            <p className="c6-texto">Cuánto te deben, cuánto debes y cómo cierra el mes.</p>
            <Link to="/register" className="c6-btn c6-btn--blanco c6-btn--chico">Probar la plataforma <ArrowRight size={15} /></Link>
          </div>
          <div className="c6-panel c6-panel--ventana">
            <div className="c6-app">
              <div className="c6-app__barra" aria-hidden="true"><i /><i /><i /><Marca size={18} /></div>
              <div className="c6-app__lado" aria-hidden="true">
                <MessageSquare className="is-activo" size={17} />
                {MODULOS.slice(0, 5).map(({ id, Icono }) => <Icono key={id} size={17} strokeWidth={1.6} />)}
              </div>
              <div className="c6-app__cuerpo">
                <Conversa
                  etiqueta="Ejemplo: se pregunta cuánto deben este mes; Afable responde $1.920.000 en 3 facturas vencidas y las muestra en una tabla."
                  pedido="¿Cuánto me deben este mes?" trabajando="Revisando tus facturas…" hecho="Revisó Por cobrar"
                  entrada="Pídele algo a Afable…" respuesta="$1.920.000 en 3 facturas vencidas. ¿Te armo los recordatorios?"
                  tarjeta={() => (
                    <table className="c6-tabla">
                      <thead><tr><th>Factura</th><th>Cliente</th><th>Monto</th><th>Vencida</th></tr></thead>
                      <tbody>{VENCIDAS.map((f) => <tr key={f[0]}>{f.map((x) => <td key={x}>{x}</td>)}</tr>)}</tbody>
                    </table>
                  )} />
              </div>
            </div>
          </div>
        </section>

        <section className="c6-seccion" id="seguridad">
          <div className="c6-cabeza">
            <h2>Tus datos, protegidos.</h2>
            <div className="c6-cabeza__boton"><Link to="/seguridad" className="c6-btn c6-btn--blanco c6-btn--chico">Ver la política de seguridad <ArrowRight size={15} /></Link></div>
          </div>
          <ul className="c6-panel c6-modulos c6-modulos--seguridad">
            {SEGURIDAD.map(({ Icono, titulo, texto }) => (
              <li key={titulo}>
                <span className="c6-ficha c6-ficha--chica"><Icono size={16} strokeWidth={1.7} /></span>
                <div><h3>{titulo}</h3><p>{texto}</p></div>
              </li>
            ))}
          </ul>
        </section>

        <section className="c6-seccion c6-preguntas" id="preguntas">
          <div className="c6-preguntas__lado">
            <h2>Preguntas antes de empezar.</h2>
          </div>
          <div className="c6-preguntas__lista">
            {PREGUNTAS.map((q) => <Pregunta key={q.p} {...q} />)}
            <a href="#agendar" className="c6-otra"><Signo size={24} solido /> Agendar una demo<i><ArrowRight size={16} /></i></a>
          </div>
        </section>

        <section className="c6-seccion" id="agendar">
          <div className="c6-cabeza">
            <h2>Agenda una demostración.</h2>
            <p className="c6-texto">20 minutos para ver Afable con los datos de tu empresa. Elige el día y la hora que te acomoden.</p>
          </div>
          <div className="c6-panel c6-agenda"><AgendarDemo /></div>
        </section>

        <section className="c6-cierre">
          <h2>Agrega agentes a tu operación.</h2>
          <figure className="c6-foto c6-foto--izq"><img src={fotoControl} alt="" loading="lazy" /></figure>
          <figure className="c6-foto c6-foto--der"><img src={fotoRover} alt="" loading="lazy" /></figure>
          <Link to="/register" className="c6-gigante">Crear cuenta</Link>
          <Link to="/login" className="c6-ingresar">Ingresar</Link>
        </section>
      </main>

      <footer className="c6-pie" ref={pie}>
        <div className="c6-pie__curva" />
        <div className="c6-pie__fila">
          <div className="c6-pie__marca"><Marca /><p>El backoffice de las empresas y emprendimientos.</p></div>
          <div><h3>Producto</h3><a href="#agentes">Agentes</a><a href="#facturar">Facturación</a><a href="#como-funciona">Cómo funciona</a><a href="#mcp">Tu IA</a></div>
          <div><h3>Empresa</h3><Link to="/seguridad">Seguridad</Link><Link to="/privacidad">Privacidad</Link><Link to="/terminos">Términos</Link></div>
          <div><h3>Cuenta</h3><Link to="/register">Crear cuenta</Link><Link to="/login">Ingresar</Link><a href="#agendar">Agendar demo</a></div>
        </div>
        <div className="c6-pie__base"><span>© 2026 Afable</span><span>Fotografías: NASA · NASA/JPL-Caltech/MSSS</span></div>
        <SignoPie />
      </footer>

      <a href="#agendar" className={`c6-flotante${botonEnPie ? ' is-claro' : ''}`} aria-label="Agendar una demo">
        <Signo size={26} solido conScroll color={botonEnPie ? '36,36,36' : '255,255,255'} />
      </a>
    </div>
    </>
  );
}
