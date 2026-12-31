import { Link } from 'react-router-dom';
import { ArrowRight, Check, KeyRound, Lock, ShieldCheck, Sparkles, Users, X } from 'lucide-react';
import EscenaFacturar from './escenas/EscenaFacturar';
import HeroMarco, { FONDOS, useFondos } from './escenas/HeroMarco';
import { AgentesAnimados } from './escenas/EscenasAgentes';
import PasosAnimados from './escenas/PasosAnimados';
import McpAnimado from './escenas/McpAnimado';
import BienvenidaModal from './escenas/BienvenidaModal';
import LogoNegro from './escenas/LogoNegro';
import AsteriscoGiratorio from './escenas/AsteriscoGiratorio';
import { AgendarDemo, LOGOS, MenuPrincipal } from './Landing2Page';
import './Landing2Page.css';
import './Landing2Sobrio.css';
import './Landing3.css';
import './Landing4.css';

/*
 * Landing de prueba (19-11-2026), en /landing-prueba: copia de la principal (Landing3Page) con dos
 * cambios, siguiendo la estructura de las startups recientes de Y Combinator: el titular "Agentes
 * administrativos para tu operación" y, al lado, la pantalla de Afable sobre fondo liso, sin video.
 * Después (19-11-2026): una sección de seguridad antes de las preguntas, y fuera "ERP agéntico" de la pregunta, de la tabla y del pie.
 * Y (19-11-2026): una sola puerta en el hero ("Probar la plataforma" o agendar), "Tú confirmas" en la
 * bajada, sin la frase de testimonio sin firma, y las formas de
 * uso y MCP después de la facturación: arriba, quien llega entiende primero qué hace Afable.
 *
 * La landing principal desde el 11-11-2026 (antes en prueba en /landing-nueva). Ideas de Alexis: "Simplifica la operación de tu empresa con IA",
 * "El primer ERP agéntico", "Agrega agentes a tu operación", dos formas de usarlo (plataforma
 * web para el dueño, API para la empresa, que incluye los proyectos sobre SAP, Oracle u Odoo),
 * la facturación y la conciliación al centro, y el contraste con los ERP de implementaciones
 * eternas. Va de tú, como los videos. Reutiliza las escenas de la landing 2.
 */

const LINKS = [
  { href: '#como-funciona', label: 'Cómo funciona' },
  { href: '#agentes',   label: 'Agentes' },
  { href: '#facturar',  label: 'Facturación' },
  { href: '#erp',       label: 'Con tu ERP' },
  { href: '#preguntas', label: 'Preguntas' },
  { href: '#agendar',   label: 'Agendar demo' },
];

// Cómo funciona, en tres pasos generales (11-11-2026): refuerza que se empieza sin implementación.
const PASOS = [
  { titulo: 'Conecta', texto: 'Tu SII, tu banco y, si tienes, tu ERP. En minutos, no en meses.' },
  { titulo: 'Pide', texto: 'Escribe en el chat lo que necesitas: facturar, conciliar, cobrar, preparar el F29.' },
  { titulo: 'Confirma', texto: 'Tu agente lo hace y te muestra el resultado antes de confirmar por su cuenta.' },
];

// El contraste con los ERP tradicionales, sin nombrar marcas.
const CONTRASTE = [
  { tema: 'Implementación', antes: 'Meses', afable: 'El mismo día' },
  { tema: 'Cómo se usa', antes: 'Capacitación y consultores', afable: 'Lo pides en un chat' },
  { tema: 'Costo', antes: 'Licencias más implementación', afable: 'Un plan mensual' },
];

// Seguridad: solo lo que hace el sistema hoy (ver /seguridad y services/encryption.py).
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
    p: '¿Tengo que dejar el sistema que uso hoy?',
    r: 'No. Afable se conecta a donde hoy facturas y llevas la contabilidad, y trabaja sobre eso. Si tu empresa usa SAP, Oracle u Odoo, la API conecta los agentes a ese sistema.',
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

export default function Landing4Page() {
  const fondos = useFondos();
  return (
    <div className="lp lp2 lp3 lp4">
      <MenuPrincipal links={LINKS} />
      <AsteriscoGiratorio />
      <BienvenidaModal />

      {/* 1 · Hero: titular y una sola puerta. */}
      <HeroMarco
        fondo={fondos.hero}
        titulo={<h1 className="lp-h1">Agentes administrativos<br />para tu <span className="lp-degradado">operación.</span></h1>}
        lado={(
          <>
            <p className="lp-lead">
              Gestiona y automatiza las tareas administrativas con nuestros agentes de
              Finanzas, Contabilidad y más, desde un chat. Tú confirmas antes de que algo cambie.
            </p>
            <div className="lp-acciones">
              <Link to="/register" className="lp-btn lp-btn--grande lp-btn--principal">Probar la plataforma</Link>
              <a href="#agendar" className="lp-btn lp-btn--texto">Agendar una demo <ArrowRight size={15} /></a>
            </div>
          </>
        )}
      />

      {/* 2 · Con qué se integra. */}
      <section className="lp-logos" id="integraciones">
        <div className="lp-wrap lp-logos__wrap">
          <h2 className="lp-logos__titulo">Integrado a las herramientas que ya usas.</h2>
          <div className="lp-logos__marco">
            <div className="lp-logos__ventana">
              <div className="lp-logos__cinta">
                {[...LOGOS, ...LOGOS].map((l, i) => (
                  <img key={i} src={l.src} alt={i < LOGOS.length ? l.alt : ''}
                    aria-hidden={i >= LOGOS.length} style={{ height: l.h }} />
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3 · Cómo funciona: tres pasos animados, justo bajo las integraciones. */}
      <section className="lp-seccion" id="como-funciona">
        <div className="lp-wrap">
          <h2 className="lp-h2">Empieza hoy, sin implementación.</h2>
          <PasosAnimados pasos={PASOS} />
        </div>
      </section>

      {/* 4 · Agrega agentes: un especialista en cada área. */}
      <section className="lp-seccion lp-seccion--fog" id="agentes">
        <div className="lp-wrap">
          <h2 className="lp-h2">Agrega agentes a tu operación.</h2>
          <p className="lp-lead">
            Un especialista en cada área: Ventas, Compras, Contabilidad y Finanzas. Le pides que gestione las
            cosas por ti.
          </p>
          <AgentesAnimados />
        </div>
      </section>

      {/* 6 · Facturar desde el chat. */}
      <section className="lp-seccion" id="facturar">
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

      {/* 5 · Con tu ERP (19-11-2026): reemplaza a "Tres formas de usar Afable", que dividía a quien
          llegaba en tres públicos. Las apps propias se conversan en la reunión. */}
      <section className="lp-seccion lp4-erp" id="erp">
        <div className="lp-wrap">
          <div className="lp4-erp__franja">
            <p><b>¿Ya usas un sistema como SAP, Oracle u Odoo?</b> Conectamos los agentes a tu sistema.</p>
            <a href="#agendar" className="lp-btn lp-btn--grande lp-btn--principal">Agendar una reunión <ArrowRight size={16} /></a>
          </div>
        </div>
      </section>

      {/* 5b · MCP (11-11-2026): gestionar la empresa desde la IA que ya usas, como sección aparte. */}
      <section className="lp-seccion lp-oscuro lp3-oscuro" id="mcp">
        <div className="lp-wrap lp-dos">
          <div>
            <span className="lp-medida__etiqueta"><Sparkles size={13} /> MCP</span>
            <h2 className="lp-h2">Gestiona tu empresa desde <em>tu IA.</em></h2>
            <p className="lp-lead">
              Conecta Afable por MCP a la IA que ya usas: ChatGPT, Claude, Gemini, Copilot o Perplexity. Pídele que
              facture, concilie o te diga cuánto te deben, con los datos reales de tu empresa.
            </p>
            <div className="lp-acciones">
              <a href="#agendar" className="lp-btn lp-btn--grande lp-medida__boton">Agendar una reunión <ArrowRight size={16} /></a>
            </div>
          </div>
          <McpAnimado />
        </div>
      </section>

      {/* 7 · El contraste: un ERP más afable. */}
      <section className="lp-seccion" id="contraste">
        <div className="lp-wrap">
          <h2 className="lp-h2">Sin implementaciones eternas.</h2>
          <p className="lp-lead">Sin sistemas complejos y sin licencias caras.</p>
          <div className="lp3-tabla" role="table" aria-label="ERP tradicional comparado con Afable">
            <div className="lp3-tabla__fila lp3-tabla__cab" role="row">
              <span role="columnheader" />
              <span role="columnheader">ERP tradicional</span>
              <span role="columnheader" className="lp3-tabla__afable"><LogoNegro size={18} /></span>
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

      {/* 7b · Seguridad (19-11-2026): lo primero que pregunta quien conecta su SII y su banco. */}
      <section className="lp-seccion lp-seccion--fog" id="seguridad">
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

      {/* 8 · Preguntas */}
      <section className="lp-seccion" id="preguntas">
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

      {/* 9 · Agendar */}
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

      {/* 10 · Pie */}
      <footer className="lp-footer lp2-pie">
        <div className="lp-wrap lp2-pie__arriba">
          <div className="lp2-pie__cierre">
            <h2 className="lp-h2">Agrega agentes a tu <span className="lp-degradado">operación.</span></h2>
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
              <a href="#erp">Con tu ERP</a>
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
          <span>Agentes administrativos para tu operación.</span>
          <span className="lp2-pie__anio">© 2026 Afable</span>
        </div>
        <div className="lp-wrap lp2-creditos">
          Imágenes: {Object.entries(fondos).filter(([lugar]) => lugar !== 'hero').map(([, f]) => f).map((f) => FONDOS[f].credito).join(' · ')}.
        </div>
      </footer>
    </div>
  );
}
