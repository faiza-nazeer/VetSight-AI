import { Link } from 'react-router-dom';
import { useI18n } from '../../i18n/I18nContext';

export function BrandMark({ size = 40 }) {
  return <img src="/vetsight-mark.png" alt="" width={size * 1.15} height={size} style={{ objectFit: 'contain', filter: 'drop-shadow(0 0 10px rgba(52, 211, 153, 0.45))' }} />;
}

// light = sits on a dark surface. tagline = show the descriptor under the name.
export default function Brand({ to = '/', light, size = 40, tagline }) {
  const { t } = useI18n();
  return (
    <Link to={to} aria-label="VetSight AI" style={{ display: 'inline-flex', alignItems: 'center', gap: 12, textDecoration: 'none', color: light ? '#fff' : 'var(--green-900)' }}>
      <BrandMark size={size} />
      <span style={{ display: 'flex', flexDirection: 'column', lineHeight: 1.15, direction: 'ltr', textAlign: 'start' }}>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, fontFamily: "'Bricolage Grotesque', 'Source Sans 3', sans-serif", fontWeight: 700, fontSize: '1.3rem', letterSpacing: '-0.02em' }}>
          VetSight
          <span style={{ fontFamily: "'Source Sans 3', sans-serif", fontSize: '0.68rem', fontWeight: 700, letterSpacing: '0.04em', padding: '1px 6px', borderRadius: 6, background: 'rgba(240,196,92,0.16)', color: light ? '#f5c85a' : 'var(--wheat-600)', border: '1px solid rgba(240,196,92,0.4)' }}>AI</span>
        </span>
        {tagline && <span style={{ fontSize: '0.8rem', fontWeight: 400, color: light ? '#8fb9a5' : 'var(--ink-3)', marginTop: 2 }}>{t('brand.tag')}</span>}
      </span>
    </Link>
  );
}
