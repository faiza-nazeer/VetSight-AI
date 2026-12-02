import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { Inbox, LogOut, Menu, X } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useI18n } from '../../i18n/I18nContext';
import Brand from './Brand';
import LanguageToggle from './LanguageToggle';
import NotificationBell from './NotificationBell';
import { NAV, SHARED_NAV } from './nav';
import s from './layout.module.css';

const daypart = () => {
  const h = new Date().getHours();
  return h < 12 ? 'morning' : h < 17 ? 'afternoon' : 'evening';
};

export default function AppShell() {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  const navigate = useNavigate();

  useEffect(() => { setOpen(false); window.scrollTo(0, 0); }, [loc.pathname]);

  const groups = [...(NAV[user.role] || []), SHARED_NAV];
  const initials = user.name.replace(/^Dr\.?\s*/i, '').split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();

  // Dashboards own the topbar headline (the greeting is their h1); inner pages show where you are instead.
  const isDash = loc.pathname.endsWith('/dashboard');
  const current = groups.find((g) => g.items.some((it) => loc.pathname.startsWith(it.to)));
  const greetName = user.role === 'farmer' ? user.name.split(' ')[0] : user.name;
  const subKey = { farmer: 'dash.farmerSub', vet: 'dash.vetSub', admin: 'admin.sub' }[user.role];

  const cta = user.role === 'vet' ? { to: '/vet/requests', label: t('nav.requests'), icon: Inbox } : null;

  return (
    <div className={s.shell}>
      <a href="#main" className={s.skip}>{t('common.skip')}</a>
      <aside className={`${s.sidebar} ${open ? s.sidebarOpen : ''}`} aria-label={t('common.menu')}>
        <div className={s.sideTop}>
          <Brand to="/" light tagline />
          <button type="button" className={s.closeSide} onClick={() => setOpen(false)} aria-label={t('common.close')}><X size={22} /></button>
        </div>
        <nav className={s.nav}>
          {groups.map((g) => (
            <div key={g.group} className={s.navGroup} role="group" aria-label={t(`navgroup.${g.group}`)}>
              <div className={s.navLabel} aria-hidden="true">{t(`navgroup.${g.group}`)}</div>
              {g.items.map((it) => (
                <NavLink key={it.to} to={it.to} className={({ isActive }) => `${s.navLink} ${isActive ? s.active : ''}`}>
                  <it.icon size={19} aria-hidden="true" />
                  <span>{t(`nav.${it.key}`)}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className={s.sideLang}><LanguageToggle /></div>
        <div className={s.userCard}>
          <span className={s.avatar} aria-hidden="true">{initials}</span>
          <div className={s.userMeta}>
            <strong>{user.name}</strong>
            <span>{t(`role.${user.role}`)}</span>
          </div>
        </div>
        <button type="button" className={s.logout} onClick={() => { logout(); navigate('/'); }}>
          <LogOut size={18} aria-hidden="true" /><span>{t('auth.logout')}</span>
        </button>
      </aside>
      {open && <div className={s.scrim} onClick={() => setOpen(false)} />}
      <div className={s.main}>
        <header className={s.topbar}>
          <button type="button" className={`${s.topBtn} ${s.burger}`} onClick={() => setOpen(true)} aria-label={t('common.menu')}><Menu size={22} /></button>
          <div className={s.headline}>
            {isDash ? (
              <>
                <h1>{t(`dash.greet.${daypart()}`, { name: greetName })}</h1>
                {subKey && <p>{t(subKey)}</p>}
              </>
            ) : (
              current && <p className={s.crumb}>{t(`navgroup.${current.group}`)}</p>
            )}
          </div>
          <div className={s.spacer} />
          <div className={s.topLang}><LanguageToggle /></div>
          <NotificationBell />
          {cta && (
            <Link to={cta.to} className={s.cta}><cta.icon size={18} aria-hidden="true" /><span className={s.ctaText}>{cta.label}</span></Link>
          )}
        </header>
        <main id="main" className={s.content} tabIndex={-1}>
          <div key={loc.pathname} className={s.pageIn}><Outlet /></div>
        </main>
      </div>
    </div>
  );
}
