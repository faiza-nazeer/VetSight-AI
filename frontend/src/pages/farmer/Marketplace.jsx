import { ExternalLink, MapPin, ShieldAlert } from 'lucide-react';
import { useI18n } from '../../i18n/I18nContext';
import { Alert, Badge, Button, Card, PageHeader } from '../../components/ui';
import { VENDORS } from '../../data/vendors';
import s from '../pages.module.css';

// Opens the shop in a new tab so the farmer keeps their VetSight session.
const goTo = (url) => window.open(url, '_blank', 'noopener,noreferrer');

export default function Marketplace() {
  const { t, lang } = useI18n();
  return (
    <>
      <PageHeader title={t('nav.marketplace')} subtitle={t('mkt.sub')} />
      <Alert tone="warn" title={t('mkt.rxTitle')}>{t('mkt.rxNote')}</Alert>
      <div className={`${s.grid} ${s.auto}`}>
        {VENDORS.map((v) => (
          <Card key={v.id} className={s.productCard}>
            <div className={`${s.row} ${s.between}`}>
              <h3 style={{ margin: 0 }}>{v.name}</h3>
              <Badge tone="green">{v.host}</Badge>
            </div>
            <p className={s.muted} style={{ margin: 0, flex: 1 }}>{v.sells[lang] || v.sells.en}</p>
            <div className={`${s.row} ${s.small} ${s.muted}`}><MapPin size={15} aria-hidden="true" />{t('mkt.basedIn', { place: v.base === 'Nationwide' ? t('mkt.nationwide') : v.base })}</div>
            <div className={s.row} style={{ gap: '0.4rem', flexWrap: 'wrap' }}>
              {(v.perks[lang] || v.perks.en).map((p) => <Badge key={p} tone="wheat">{p}</Badge>)}
            </div>
            <Button block icon={ExternalLink} onClick={() => goTo(v.url)} aria-label={t('mkt.orderOn', { name: v.name })} title={t('mkt.opensNew', { host: v.host })}>{t('mkt.order')}</Button>
          </Card>
        ))}
      </div>
      <p className={`${s.muted} ${s.small}`} style={{ marginTop: '1rem' }}><ShieldAlert size={14} aria-hidden="true" style={{ verticalAlign: '-2px' }} /> {t('mkt.leaveNote')}</p>
    </>
  );
}
