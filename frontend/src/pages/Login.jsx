import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Languages } from 'lucide-react';
import { HOME_BY_ROLE, useAuth } from '../context/AuthContext';
import { useI18n } from '../i18n/I18nContext';
import { USE_MOCK_AUTH } from '../api/services';
import { Alert, Button, Field, Input } from '../components/ui';
import { useErrorText } from '../utils/useApiError';
import s from './auth.module.css';
import { NightBackdrop } from '../components/fx/Constellation';

const DEMO = [
  { role: 'farmer', email: 'ali@example.com' },
  { role: 'vet', email: 'sana@example.com' },
  { role: 'admin', email: 'admin@vetsight.com' },
];

export function AuthLangButton({ light }) {
  const { lang, setLang, t } = useI18n();
  return (
    <button type="button" className={`${s.langBtn} ${light ? s.langBtnLight : ''}`} onClick={() => setLang(lang === 'en' ? 'ur' : 'en')} aria-label={t('lang.switch')}>
      <Languages size={18} aria-hidden="true" /><span lang={lang === 'en' ? 'ur' : 'en'}>{lang === 'en' ? 'اردو' : 'English'}</span>
    </button>
  );
}

/* Auth layout: homepage night backdrop with the form centred on a glass card. */
export function AuthShell({ children }) {
  return (
    <div className={s.wrap}>
      <NightBackdrop />
      <header className={s.top}>
        <Link to="/" className={s.brand} aria-label="VetSight AI"><img src="/vetsight-mark.png" alt="" width="40" height="34" /><span dir="ltr">VetSight <b>AI</b></span></Link>
        <AuthLangButton light />
      </header>
      <main className={s.center}><div className={s.glass}>{children}</div></main>
    </div>
  );
}

export default function Login() {
  const { t } = useI18n();
  const { login } = useAuth();
  const navigate = useNavigate();
  const errText = useErrorText();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    if (!email.trim() || !password) { setError(t('val.required')); return; }
    setBusy(true);
    try { const user = await login(email.trim(), password); navigate(HOME_BY_ROLE[user.role], { replace: true }); } catch (err) { setError(errText(err)); setBusy(false); }
  };

  return (
    <AuthShell>
          <h1>{t('auth.welcomeBack')}</h1>
          <p style={{ color: 'var(--ink-3)' }}>{t('auth.loginIntro')}</p>
          {error && <Alert tone="danger">{error}</Alert>}
          <form onSubmit={submit} noValidate>
            <Field label={t('auth.email')} htmlFor="email" required>
              <Input id="email" type="email" autoComplete="email" inputMode="email" value={email} onChange={(e) => setEmail(e.target.value)} dir="ltr" />
            </Field>
            <Field label={t('auth.password')} htmlFor="password" required>
              <Input id="password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} dir="ltr" />
            </Field>
            <Button type="submit" block size="lg" loading={busy}>{t('auth.login')}</Button>
          </form>
          <p className={s.switch}>{t('auth.noAccount')} <Link to="/register">{t('auth.createAccount')}</Link></p>

          {USE_MOCK_AUTH && (
            <div className={s.demo}>
              <h4>{t('auth.demoAccounts')}</h4>
              <div className={s.demoRow}>
                {DEMO.map((d) => (
                  <Button key={d.role} variant="secondary" size="sm" onClick={() => { setEmail(d.email); setPassword('demo1234'); setError(''); }}>{t(`role.${d.role}`)}</Button>
                ))}
              </div>
              <p className="" style={{ margin: '0.6rem 0 0', fontSize: '0.85rem', color: 'var(--ink-3)' }}>{t('auth.demoHint')}</p>
            </div>
          )}
    </AuthShell>
  );
}
