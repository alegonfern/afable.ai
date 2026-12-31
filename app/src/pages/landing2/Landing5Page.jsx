import { Link } from 'react-router-dom';
import { ArrowRight, Check, KeyRound, Lock, ShieldCheck, Users, X } from 'lucide-react';
import EscenaFacturar from './escenas/EscenaFacturar';
import HeroMarco, { FONDOS, MarcoPintado, useFondos } from './escenas/HeroMarco';
import { AgentesAnimados } from './escenas/EscenasAgentes';
import PasosAnimados from './escenas/PasosAnimados';
import { RecorteLoQueHizoHoy } from './escenas/VistaAgente';
import { SinSistema } from './escenas/Ilustraciones';
import BienvenidaModal from './escenas/BienvenidaModal';
import LogoNegro from './escenas/LogoNegro';
import AsteriscoGiratorio from './escenas/AsteriscoGiratorio';
import { AgendarDemo, LOGOS, MenuPrincipal } from './Landing2Page';
import './Landing2Page.css';
import './Landing2Sobrio.css';
import './Landing3.css';
import './Landing4.css';
import './Landing5.css';

/*
 * Landing de prueba (27-11-2026), en /landing-prueba: toda la página se basa en el hero de Alexis,
 * "Agentes administrativos para tu empresa". Un solo cliente: empresas de 5 a 20 personas que no
 * pueden crecer por el desorden administrativo. Lo de empresas grandes (API sobre SAP, Oracle u Odoo,
 * y MCP) queda fuera de esta página. "ERP" visible. El contraste es "antes / con agentes".
 * Parte de Landing4Page (la principal), que no cambia.
 */

const LINKS = [
  { href: '#agentes', label: 'Agentes' },
  { href: '#como-funciona', label: 'Cómo funciona' },
  { href: '#seguridad', label: 'Seguridad' },
  { href: '#preguntas', label: 'Preguntas' },
  { href: '#agendar', label: 'Agendar demo' },
];

// Sin SAP ni Odoo: hablan de empresas grandes.
const LOGOS_PYME = LOGOS.filter((l) => !['SAP Business One', 'Odoo'].includes(l.alt));

const PASOS = [
  { titulo: 'Conecta', texto: 'Tu SII y tu banco. En minutos, no en meses.' },
  { titulo: 'Pide', texto: 'Escribe en el chat lo que necesitas: facturar, conciliar, cobrar, preparar el F29.' },
  { titulo: 'Confirma', texto: 'Tu agente lo hace y te muestra el resultado antes de confirmar por su cuenta.' },
];

// Antes / con agentes: las tareas de la propia empresa (de los dolores de la landing 2, de tú).
const CONTRASTE = [
  { tema: 'Facturas', antes: 'Se digitan una por una', afable: 'Las pides en el chat y quedan emitidas' },
  { tema: 'Conciliación', antes: 'Se deja para fin de mes', afable: 'El Agente de Finanzas cruza el banco todos los días' },
  { tema: 'F29', antes: 'Se arma a última hora', afable: 'Lo tienes calculado con tus libros del SII' },
  { tema: 'Cobros y pagos', antes: 'No sabes cuánto te deben ni cuánto debes', afable: 'Lo preguntas y lo ves al instante' },
];

const SEGURIDAD = [
  { icono: ShieldCheck, titulo: 'Tú confirmas', texto: 'Lo que factura, paga o registra te lo muestra antes. Solo corre por su cuenta lo que dejaste activado como automatización.' },
  { icono: KeyRound, titulo: 'Tus claves, cifradas', texto: 'Las credenciales de tus conexiones y tu certificado digital se guardan cifrados, con la llave fuera de la base de datos.' },
  { icono: Users, titulo: 'Cada persona, su rol', texto: 'El acceso se da por persona y por empresa. Quien no es miembro no ve tu información.' },
  { icono: Lock, titulo: 'Conexión segura', texto: 'Todo lo que viaja entre tu navegador y Afable va cifrado por HTTPS.' },
];

const PREGUNTAS = [
  {
    p: '¿Qué hace un agente administrativo?',
    r: 'Las tareas administrativas: tú se las pides en un chat y confirmas antes de que algo cambie.',
  },
  {
    p: '¿Reemplaza a mi equipo?',
    r: 'No. Es un compañero de trabajo que hace las tareas administrativas para que tu equipo se centre en lo que genera valor.',
  },
  {
    p: '¿Tengo que dejar el sistema que uso hoy?',
    r: 'No. Afable se conecta a donde hoy facturas y llevas la contabilidad, y trabaja sobre eso.',
  },
  {
    p: '¿Qué puedo pedirle en el chat?',
    r: 'Las tareas administrativas: facturar, registrar compras, conciliar el banco, revisar ventas y preparar el F29. Lo que cambia algo te pide confirmación.',
  },
  {
    p: '¿Cómo cargo mis datos del SII?',
    r: 'Afable te muestra paso a paso cómo bajar el Registro de Compras y Ventas y las boletas de honorarios, y los carga ahí mismo.',
  },
  {
    p: '¿Afable hace cosas sin que yo lo sepa?',
    r: 'Solo lo que dejaste activado como automatización. Cada una se ve, se pausa y se revisa en su módulo.',
  },
];

export default function Landing5Page() {
  const fondos = useFondos();
  return (
    <div className="lp lp2 lp3 lp4 lp5">
      <MenuPrincipal links={LINKS} />
      <AsteriscoGiratorio />
      <BienvenidaModal />

      {/* 1 · Hero */}
      <HeroMarco
        fondo={fondos.hero}
        titulo={<h1 className="lp-h1">Agentes administrativos<br />para tu <span className="lp-degradado">empresa.</span></h1>}
        lado={(
          <>
            <p className="lp-lead">
              Un ERP con IA que hace las tareas administrativas para que las personas se centren en lo que
              genera valor. Tú confirmas antes de que algo cambie.
            </p>
            <div className="lp-acciones">
              <Link to="/register" className="lp-btn lp-btn--grande lp-btn--principal">Probar la plataforma</Link>
              <a href="#agendar" className="lp-btn lp-btn--texto">Agendar una demo <ArrowRight size={15} /></a>
            </div>
          </>
        )}
      />

      {/* 2 · Integraciones (sin SAP ni Odoo) */}
      <section className="lp-logos" id="integraciones">
        <div className="lp-wrap lp-logos__wrap">
          <h2 className="lp-logos__titulo">Integrado a las herramientas que ya usas.</h2>
          <div className="lp-logos__marco">
            <div className="lp-logos__ventana">
              <div className="lp-logos__cinta">
                {[...LOGOS_PYME, ...LOGOS_PYME].map((l, i) => (
                  <img key={i} src={l.src} alt={i < LOGOS_PYME.length ? l.alt : ''}
                    aria-hidden={i >= LOGOS_PYME.length} style={{ height: l.h }} />
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3 · El problema */}
      <section className="lp-seccion" id="problema">
        <div className="lp-wrap lp-dos">
          <div>
            <h2 className="lp-h2">El desorden administrativo no deja crecer a tu empresa.</h2>
            <p className="lp-lead">
              Afable te libera tiempo y te ayuda a crecer. La IA y un ERP, al alcance de empresas no tan grandes.
            </p>
          </div>
          <div className="lp5-ilus"><SinSistema /></div>
        </div>
      </section>

      {/* 4 · El compañero de trabajo: la vista real del agente, "Lo que hizo hoy". */}
      <section className="lp-seccion lp-seccion--fog" id="companero">
        <div className="lp-wrap lp-dos">
          <MarcoPintado fondo={fondos.afable} className="lp5-marco"><RecorteLoQueHizoHoy /></MarcoPintado>
          <div>
            <h2 className="lp-h2">Un compañero de trabajo para tu equipo.</h2>
            <p className="lp-lead">
              Como un compañero de trabajo increíble que ayuda al personal: hace las tareas administrativas,
              te pide confirmar lo importante y te muestra lo que hizo hoy.
            </p>
          </div>
        </div>
      </section>

      {/* 5 · Agentes */}
      <section className="lp-seccion" id="agentes">
        <div className="lp-wrap">
          <h2 className="lp-h2">Agrega agentes a tu empresa.</h2>
          <p className="lp-lead">
            Un especialista en cada área: Ventas, Compras, Contabilidad y Finanzas. Le pides que gestione las
            cosas por ti.
          </p>
          <AgentesAnimados />
        </div>
      </section>

      {/* 6 · Una tarea de principio a fin */}
      <section className="lp-seccion lp-seccion--fog" id="facturar">
        <div className="lp-wrap lp-dos">
          <div>
            <h2 className="lp-h2">Factura desde el chat.</h2>
            <p className="lp-lead">
              Pídelo como se lo dirías a alguien, o pide facturar un pedido de venta. Afable emite la factura
              electrónica y la deja registrada en Ventas.
            </p>
            <p className="lp-nota">Lumbre.</p>
          </div>
          <EscenaFacturar />
        </div>
      </section>

      {/* 7 · Cómo funciona */}
      <section className="lp-seccion" id="como-funciona">
        <div className="lp-wrap">
          <h2 className="lp-h2">Empieza hoy, sin implementación.</h2>
          <PasosAnimados pasos={PASOS} />
        </div>
      </section>

      {/* 8 · Antes / con agentes */}
      <section className="lp-seccion lp-seccion--fog" id="contraste">
        <div className="lp-wrap">
          <h2 className="lp-h2">Antes y con agentes.</h2>
          <div className="lp3-tabla" role="table" aria-label="Las tareas antes y con agentes">
            <div className="lp3-tabla__fila lp3-tabla__cab" role="row">
              <span role="columnheader" />
              <span role="columnheader">Antes</span>
              <span role="columnheader" className="lp3-tabla__afable">Con agentes</span>
            </div>
            {CONTRASTE.map((c) => (
              <div key={c.tema} className="lp3-tabla__fila" role="row">
                <span role="rowheader" className="lp3-tabla__tema">{c.tema}</span>
                <span role="cell" className="lp3-tabla__antes"><X size={15} /> {c.antes}</span>
                <span role="cell" className="lp3-tabla__afable"><Check size={15} /> {c.afable}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 9 · Seguridad */}
      <section className="lp-seccion" id="seguridad">
        <div className="lp-wrap">
          <h2 className="lp-h2">Tus datos, protegidos.</h2>
          <div className="lp4-seguridad">
            {SEGURIDAD.map(({ icono: Icono, titulo, texto }) => (
              <div key={titulo} className="lp4-seguridad__item">
                <Icono size={20} />
                <h3>{titulo}</h3>
                <p>{texto}</p>
              </div>
            ))}
          </div>
          <Link to="/seguridad" className="lp-btn lp-btn--texto lp4-seguridad__mas">Ver la política de seguridad <ArrowRight size={15} /></Link>
        </div>
      </section>

      {/* 10 · Preguntas */}
      <section className="lp-seccion lp-seccion--fog" id="preguntas">
        <div className="lp-wrap lp-preguntas">
          <h2 className="lp-h2">Preguntas antes de empezar.</h2>
          {PREGUNTAS.map((q) => (
            <details key={q.p} className="lp-pregunta">
              <summary>{q.p}</summary>
              <p>{q.r}</p>
            </details>
          ))}
        </div>
      </section>

      {/* 11 · Agendar */}
      <section className="lp-seccion" id="agendar">
        <div className="lp-wrap">
          <div className="lp-centro">
            <h2 className="lp-h2">Agenda una demostración.</h2>
            <p className="lp-lead lp-lead--centro">
              20 minutos para ver Afable con los datos de tu empresa. Elige el día y la hora que te acomoden.
            </p>
          </div>
          <AgendarDemo />
        </div>
      </section>

      {/* 12 · Pie: repite el hero */}
      <footer className="lp-footer lp2-pie">
        <div className="lp-wrap lp2-pie__arriba">
          <div className="lp2-pie__cierre">
            <h2 className="lp-h2">Agentes administrativos para tu <span className="lp-degradado">empresa.</span></h2>
            <div className="lp-acciones">
              <Link to="/register" className="lp-btn lp-btn--grande lp2-pie__principal">Crear cuenta</Link>
              <Link to="/login" className="lp-btn lp-btn--grande lp2-pie__secundario">Ingresar</Link>
            </div>
          </div>
          <div className="lp2-pie__enlaces">
            <div>
              <h4>Producto</h4>
              <a href="#agentes">Agentes</a>
              <a href="#facturar">Facturación</a>
              <a href="#como-funciona">Cómo funciona</a>
            </div>
            <div>
              <h4>Empresa</h4>
              <Link to="/seguridad">Seguridad</Link>
              <Link to="/privacidad">Privacidad</Link>
              <Link to="/terminos">Términos</Link>
            </div>
          </div>
        </div>
        <div className="lp-wrap lp2-pie__base">
          <LogoNegro size={22} claro />
          <span>Hacemos tecnología más afable.</span>
          <span className="lp2-pie__anio">© 2026 Afable</span>
        </div>
        <div className="lp-wrap lp2-creditos">
          Imágenes: {Object.entries(fondos).filter(([lugar]) => lugar !== 'hero').map(([, f]) => f).map((f) => FONDOS[f].credito).join(' · ')}.
        </div>
      </footer>
    </div>
  );
}
