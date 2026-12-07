import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { HOME_BY_ROLE, useAuth } from '../context/AuthContext';
import { Bell, CalendarCheck, Languages, Map, MessageCircle, ScanSearch, Store, ArrowRight, ChevronDown, Home, LayoutGrid, Route as RouteIcon, Users, Rocket, Sprout, Stethoscope, ShieldCheck } from 'lucide-react';
import { useI18n } from '../i18n/I18nContext';
import { DISEASE_IDS } from '../data/diseases';
import s from './landing.module.css';
import { NightBackdrop } from '../components/fx/Constellation';

const FEATURES = [
  { k: 'detect', icon: ScanSearch },
  { k: 'chat', icon: MessageCircle },
  { k: 'map', icon: Map },
  { k: 'vet', icon: CalendarCheck },
  { k: 'shop', icon: Store },
  { k: 'alerts', icon: Bell },
];
const PANELS = [
  { k: 'home', icon: Home },
  { k: 'features', icon: LayoutGrid },
  { k: 'how', icon: RouteIcon },
  { k: 'roles', icon: Users },
  { k: 'join', icon: Rocket },
];
const ROLE_ICONS = { farmer: Sprout, vet: Stethoscope, admin: ShieldCheck };

/* Toggles .in on [data-reveal] elements and .live on sections as they enter/leave view, and tracks the section in view. */
function useScrollFx(root, onActive) {
  useEffect(() => {
    const el = root.current; if (!el) return undefined;
    const reveals = el.querySelectorAll('[data-reveal]');
    const panels = el.querySelectorAll('[data-panel]');
    if (typeof IntersectionObserver === 'undefined') { reveals.forEach((x) => x.classList.add(s.in)); panels.forEach((x) => x.classList.add(s.live)); return undefined; }
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add(s.in); io.unobserve(e.target); } }), { threshold: 0.18 });
    reveals.forEach((x) => io.observe(x));
    const fade = new IntersectionObserver((es) => es.forEach((e) => e.target.classList.toggle(s.live, e.isIntersecting)), { threshold: 0.12 });
    const spy = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) onActive(e.target.dataset.panel); }), { rootMargin: '-45% 0px -50% 0px' });
    panels.forEach((x) => { fade.observe(x); spy.observe(x); });
    return () => { io.disconnect(); fade.disconnect(); spy.disconnect(); };
  }, [root, onActive]);
}

function Visual({ k, t }) {
  if (k === 'detect') return (
    <div className={s.scan}>
      <div className={s.scanFrame}>
        <img src="/vetsight-mark.png" alt="" className={s.scanCow} />
        <i className={s.scanBeam} />
        <span className={`${s.corner} ${s.c1}`} /><span className={`${s.corner} ${s.c2}`} /><span className={`${s.corner} ${s.c3}`} /><span className={`${s.corner} ${s.c4}`} />
        <span className={s.spot} style={{ top: '34%', insetInlineStart: '30%' }} />
        <span className={s.spot} style={{ top: '58%', insetInlineStart: '62%', '--d': '0.6s' }} />
        <span className={s.scanTag}>{t('land.samplePhoto')}</span>
      </div>
      <div className={s.scanSide}>
        <div className={s.ring} style={{ '--p': 91 }}><strong>91%</strong></div>
        <small>{t('land.samplePossible')}</small>
        <strong className={s.scanName}>{t('disease.short.LSD')}</strong>
        <div className={s.probs}>
          {[['LSD', 91], ['FMD', 6], ['Pinkeye', 3]].map(([d, v]) => (
            <div key={d}><span>{t(`disease.short.${d}`)}</span><i><b style={{ width: `${v}%` }} /></i><em>{v}%</em></div>
          ))}
        </div>
        <span className={s.riskChip}>{t('land.sampleRisk')}: {t('risk.High')}</span>
      </div>
    </div>
  );
  if (k === 'chat') return (
    <div className={s.chat}>
      <div className={`${s.bubble} ${s.me}`}><i style={{ width: '70%' }} /><i style={{ width: '45%' }} /></div>
      <div className={`${s.bubble} ${s.bot}`}><MessageCircle size={16} /><i style={{ width: '85%' }} /><i style={{ width: '60%' }} /><i style={{ width: '72%' }} /></div>
      <div className={`${s.bubble} ${s.me}`}><i style={{ width: '50%' }} /></div>
      <div className={s.typing}><b /><b /><b /></div>
    </div>
  );
  if (k === 'map') return (
    <div className={s.map}>
      {Array.from({ length: 48 }, (_, i) => <span key={i} className={[s.cell, i % 7 === 2 ? s.cHigh : i % 5 === 1 ? s.cMed : ''].join(' ')} />)}
      <div className={s.pin}><Map size={18} /></div>
    </div>
  );
  if (k === 'vet') return (
    <div className={s.cal}>
      <div className={s.calHead}><CalendarCheck size={18} /><i /></div>
      <div className={s.calGrid}>{Array.from({ length: 21 }, (_, i) => <span key={i} className={i === 9 ? s.picked : i % 4 === 0 ? s.busy : ''} />)}</div>
    </div>
  );
  if (k === 'shop') return (
    <div className={s.shop}>
      {[0, 1, 2, 3].map((i) => <div key={i} className={s.product}><span className={s.pill} /><i /><i style={{ width: '50%' }} /></div>)}
    </div>
  );
  return (
    <div className={s.alerts}>
      {[s.aHigh, s.aMed, s.aLow].map((c, i) => <div key={i} className={`${s.alert} ${c}`} style={{ '--d': `${i * 0.12}s` }}><Bell size={16} /><div><i /><i style={{ width: '55%' }} /></div></div>)}
    </div>
  );
}

export default function Landing() {
  const { t, lang, setLang } = useI18n();
  const { user } = useAuth();
  const accountLabel = user?.name || t('auth.login');
  const accountTarget = user ? HOME_BY_ROLE[user.role] : '/login';
  const root = useRef(null);
  const [active, setActive] = useState('home');
  useScrollFx(root, setActive);
  const go = (k) => { const el = document.getElementById(`sec-${k}`); if (el && el.scrollIntoView) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); setActive(k); };
  return (
    <div className={s.page} ref={root}>
      <NightBackdrop />

      <header className={s.nav}>
        <div className={s.navIn}>
          <button type="button" className={s.brand} onClick={() => go('home')} aria-label="VetSight AI">
            <img src="/vetsight-mark.png" alt="" width="44" height="38" /><span dir="ltr">VetSight <b>AI</b></span>
          </button>
          <nav className={s.tabs} aria-label={t('land.nav')}>
            {PANELS.map((p) => (
              <button key={p.k} type="button" className={`${s.tab} ${active === p.k ? s.tabOn : ''}`} aria-current={active === p.k ? 'page' : undefined} onClick={() => go(p.k)} title={t(`land.nav.${p.k}`)}>
                <p.icon size={18} aria-hidden="true" /><span>{t(`land.nav.${p.k}`)}</span>
              </button>
            ))}
          </nav>
          <div className={s.grow} />
          <button type="button" className={s.langBtn} onClick={() => setLang(lang === 'en' ? 'ur' : 'en')} aria-label={t('lang.switch')}>
            <Languages size={18} aria-hidden="true" /><span lang={lang === 'en' ? 'ur' : 'en'}>{lang === 'en' ? 'اردو' : 'English'}</span>
          </button>
          <Link to={accountTarget} className={s.navGhost}>{accountLabel}</Link>
          {!user && <Link to="/register" className={s.navSolid}>{t('auth.register')}</Link>}
        </div>
      </header>

      <main>
      <section id="sec-home" data-panel="home" className={`${s.panel} ${s.hero}`}>
        <div className={s.markWrap} aria-hidden="true">
          <span className={s.orbit} /><span className={`${s.orbit} ${s.orbit2}`} />
          <img src="/vetsight-mark.png" alt="" width="360" height="310" className={s.mark} fetchpriority="high" />
        </div>
        <p className={s.wordmark} dir="ltr">VetSight <span>AI</span></p>
        <h1 className={s.title}>{t('land.title')}</h1>
        <p className={s.lead}>{t('land.lead')}</p>
        <div className={s.ctas}>
          {!user && <Link to="/register" className={s.ctaMain}>{t('land.ctaPrimary')} <ArrowRight size={18} className="flip-rtl" aria-hidden="true" /></Link>}
          <Link to={accountTarget} className={s.ctaGhost}>{accountLabel}</Link>
        </div>
        <div className={s.diseases} aria-label={t('land.diseasesLabel')}>
          {DISEASE_IDS.map((d) => <span key={d} className={s.disease}><i />{t(`disease.short.${d}`)}</span>)}
        </div>
        <p className={s.note}>{t('land.note')}</p>
        <button type="button" onClick={() => go('features')} className={s.scrollCue} aria-label={t('land.featTitle')}><ChevronDown size={22} /></button>
      </section>

      <section id="sec-features" data-panel="features" className={`${s.panel} ${s.showcase}`}>
        <div className={s.showHead} data-reveal>
          <span className={s.kicker}>VetSight AI</span>
          <h2>{t('land.featTitle')}</h2>
          <p>{t('land.featText')}</p>
        </div>
        {FEATURES.map((f, i) => (
          <article key={f.k} className={`${s.row} ${i % 2 ? s.flip : ''}`} data-reveal>
            <div className={s.rowText}>
              <span className={s.fIcon}><f.icon size={22} aria-hidden="true" /></span>
              <span className={s.num}>0{i + 1}</span>
              <h3>{t(`land.f.${f.k}.t`)}</h3>
              <p>{t(`land.f.${f.k}.d`)}</p>
            </div>
            <div className={s.stage}><Visual k={f.k} t={t} /></div>
          </article>
        ))}
      </section>

      <section id="sec-how" data-panel="how" className={`${s.panel} ${s.section}`}>
        <h2 className={s.center} data-reveal>{t('land.howTitle')}</h2>
        <ol className={s.steps}>
          {[1, 2, 3].map((n) => (
            <li key={n} data-reveal style={{ '--d': `${n * 0.1}s` }}><span className={s.stepNum}>{n}</span><h3>{t(`land.step${n}Title`)}</h3><p>{t(`land.step${n}Text`)}</p></li>
          ))}
        </ol>
      </section>

      <section id="sec-roles" data-panel="roles" className={`${s.panel} ${s.section}`}>
        <h2 className={s.center} data-reveal>{t('land.rolesTitle')}</h2>
        <div className={s.roles}>
          {['farmer', 'vet', 'admin'].map((r, i) => {
            const Icon = ROLE_ICONS[r];
            return <div key={r} className={s.role} data-reveal style={{ '--d': `${i * 0.1}s` }}><span className={s.fIcon}><Icon size={22} aria-hidden="true" /></span><h3>{t(`role.${r}`)}</h3><p>{t(`land.r.${r}`)}</p></div>;
          })}
        </div>
      </section>

      <section id="sec-join" data-panel="join" className={`${s.panel} ${s.cta}`}>
        <h2>{t('land.ctaTitle')}</h2>
        <p>{t('land.ctaText')}</p>
        {!user && <Link to="/register" className={s.ctaMain}>{t('land.ctaPrimary')} <ArrowRight size={18} className="flip-rtl" aria-hidden="true" /></Link>}
        {user && <Link to={accountTarget} className={s.ctaMain}>{accountLabel} <ArrowRight size={18} className="flip-rtl" aria-hidden="true" /></Link>}
      </section>
      </main>

      <footer className={s.footer}>
        <p>{t('land.disclaimer')}</p>
        <p>{t('land.fyp')}</p>
      </footer>
    </div>
  );
}
