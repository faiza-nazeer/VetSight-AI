import { useI18n } from '../../i18n/I18nContext';
import s from './layout.module.css';

// Two-segment pill: EN | اردو
export default function LanguageToggle() {
  const { lang, setLang, t } = useI18n();
  return (
    <div className={s.langPill} role="group" aria-label={t('lang.switch')}>
      <button type="button" lang="en" aria-pressed={lang === 'en'} onClick={() => setLang('en')}>EN</button>
      <button type="button" lang="ur" aria-pressed={lang === 'ur'} onClick={() => setLang('ur')}>اردو</button>
    </div>
  );
}
