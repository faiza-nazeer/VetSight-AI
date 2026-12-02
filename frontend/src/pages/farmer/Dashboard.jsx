import { Link } from 'react-router-dom';
import { CalendarCheck, ClipboardList, MessageCircle, ScanSearch, Store } from 'lucide-react';
import { api } from '../../api/services';
import { useAuth } from '../../context/AuthContext';
import { useI18n } from '../../i18n/I18nContext';
import { useAsync } from '../../utils/useAsync';
import { Badge, Button, Card, EmptyState, ErrorState, Loading, RiskBadge, StatusBadge } from '../../components/ui';
import { DISEASE_IDS } from '../../data/diseases';
import { districtLabel } from '../../data/punjab';
import { fmtDate, fmtDateTime } from '../../utils/format';
import { diseaseName } from '../../utils/labels';
import s from '../pages.module.css';
import d from './dashboard.module.css';

const LEVEL_RANK = { High: 3, Medium: 2, Low: 1 };
const LEVEL_CLS = { High: d.lvHigh, Medium: d.lvMed, Low: d.lvLow };
const LEVEL_TEXT = { High: d.bad, Medium: d.warn, Low: d.good };

export default function FarmerDashboard() {
  const { user } = useAuth();
  const { t, lang, pick } = useI18n();
  const { data, loading, error, reload } = useAsync(async () => {
    const farms = await api.listFarms();
    const region = farms[0]?.region || user.location?.region;
    const [records, appts, risk, diseases] = await Promise.all([
      api.listRecords(), api.listAppointments(), region ? api.listRisk({ region }) : [], api.listDiseases(),
    ]);
    return { farms, records, appts, risk, diseases, region };
  }, []);

  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const { farms, records, appts, risk, diseases, region } = data;

  const animals = farms.reduce((n, f) => n + (Number(f.cattleCount) || 0), 0);
  const female = farms.reduce((n, f) => n + (Number(f.femaleCount) || 0), 0);
  const male = farms.reduce((n, f) => n + (Number(f.maleCount) || 0), 0);
  const healthy = records.filter((r) => r.diagnosis.disease === 'Healthy').length;
  const healthyPct = records.length ? Math.round((healthy / records.length) * 100) : null;

  const topRisk = [...risk].sort((a, b) => (LEVEL_RANK[b.riskLevel] - LEVEL_RANK[a.riskLevel]) || (b.probability - a.probability))[0];
  const upcoming = appts
    .filter((a) => ['requested', 'confirmed', 'rescheduled'].includes(a.status) && new Date(a.scheduledAt) > new Date())
    .sort((a, b) => a.scheduledAt.localeCompare(b.scheduledAt));
  const next = upcoming[0];
  const initials = (n) => (n || '').replace(/^Dr\.?\s*/i, '').split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase();

  const tiles = [
    { to: '/farmer/detect', icon: ScanSearch, title: t('nav.detect'), sub: t('dash.act.detect'), primary: true },
    { to: '/farmer/chatbot', icon: MessageCircle, title: t('nav.chatbot'), sub: t('dash.act.chat') },
    { to: '/farmer/appointments', icon: CalendarCheck, title: t('appt.book'), sub: t('dash.act.book') },
    { to: '/farmer/marketplace', icon: Store, title: t('nav.marketplace'), sub: t('dash.act.shop') },
  ];

  return (
    <div className={d.page}>
      {farms.length === 0 && (
        <div className={s.callout}>
          <div><h3>{t('dash.addFarmTitle')}</h3><p>{t('dash.addFarmText')}</p></div>
          <Link to="/farmer/farm"><Button variant="wheat">{t('farm.add')}</Button></Link>
        </div>
      )}

      <section className={d.trio} aria-label={t('dash.overview')}>
        <Link to="/farmer/farm" className={d.sCard}>
          <div className={d.sHead}>
            <span className={d.sLabel}>{t('dash.herd')}</span>
            {healthyPct != null && <Badge tone="low" dot>{t('dash.healthyPct', { n: healthyPct })}</Badge>}
          </div>
          <div className={d.sMain}><span className={d.sBig}>{animals}</span><span className={d.sUnit}>{t('dash.animalsReg')}</span></div>
          <div className={d.sFoot}>
            <span>{female} {t('gender.female')}<i className={d.sep} />{male} {t('gender.male')}</span>
            <span className={d.good}>{t('dash.checks', { n: records.length })}</span>
          </div>
        </Link>

        <Link to="/farmer/risk-map" className={d.sCard}>
          <div className={d.sHead}>
            <span className={d.sLabel}>{t('dash.nearbyRisk')}</span>
            {topRisk && <RiskBadge level={topRisk.riskLevel} />}
          </div>
          <div className={d.sMain}>
            {region ? <span className={d.sBig + ' ' + d.text}>{districtLabel(region, lang)}</span> : <span className={`${d.sBig} ${d.text} ${d.quiet}`}>{t('dash.noRegion')}</span>}
          </div>
          <div className={d.sFoot}>
            {topRisk ? <span className={LEVEL_TEXT[topRisk.riskLevel]}>{t('dash.highest', { disease: diseaseName(pick, diseases, topRisk.disease) })}</span> : <span />}
            <span className={d.sLink}>{t('dash.openMap')}</span>
          </div>
        </Link>

        <div className={d.sCard}>
          <div className={d.sHead}>
            <span className={d.sLabel}>{t('dash.nextVisit')}</span>
            {next && <span className={d.sUnit}>{fmtDateTime(next.scheduledAt, lang)}</span>}
          </div>
          <div className={d.sMain}>
            {next ? <span className={`${d.sBig} ${d.text}`}>{next.doctorName}</span> : <span className={`${d.sBig} ${d.text} ${d.quiet}`}>{t('dash.noVisit')}</span>}
          </div>
          <div className={d.sFoot}>
            <span>{next ? t(`visit.${next.appointmentType}`) : t('dash.noAppt')}</span>
            <Link to="/farmer/appointments" className={d.sLink}>{next ? t('common.details') : t('appt.book')}</Link>
          </div>
        </div>
      </section>

      <nav className={d.tiles} aria-label={t('dash.quick')}>
        {tiles.map((x) => (
          <Link key={x.to} to={x.to} className={`${d.tile} ${x.primary ? d.primary : ''}`}>
            <span className={d.tileIcon}><x.icon size={20} aria-hidden="true" /></span>
            <div><strong>{x.title}</strong><span className={d.sub}>{x.sub}</span></div>
          </Link>
        ))}
      </nav>

      <div className={d.cols}>
        <Card title={t('dash.recentRecords')} subtitle={t('dash.recentSub')} actions={<Link to="/farmer/records">{t('dash.viewHistory')}</Link>} pad={false}>
          {records.length === 0 ? (
            <EmptyState icon={ClipboardList} title={t('rec.emptyTitle')} text={t('rec.emptyText')} />
          ) : (
            <ul className={d.recs} style={{ paddingTop: '1.1rem' }}>
              {records.slice(0, 4).map((r) => {
                const ok = r.status === 'healthy' || r.status === 'recovered';
                return (
                  <li key={r._id} className={d.rec}>
                    <span className={`${d.recId} ${ok ? d.ok : ''}`}>#{String(r.imageId || r._id).replace(/^IMG-/, '')}</span>
                    <div>
                      <div className={d.recName}>{diseaseName(pick, diseases, r.diagnosis.disease)}</div>
                      <div className={d.recMeta}>{t(`gender.${r.gender}`)}<i className={d.sep} />{r.ageYears} {t('dash.yrs')}<i className={d.sep} />{fmtDate(r.createdAt, lang)}</div>
                    </div>
                    <Link to="/farmer/records" className={d.recView}>{t('dash.view')}</Link>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <div className={s.stack}>
          <Card title={region ? t('dash.riskIn', { region: districtLabel(region, lang) }) : t('nav.riskMap')} subtitle={t('dash.riskSub')} actions={<Link to="/farmer/risk-map">{t('dash.openMap')}</Link>}>
            <div className={d.radar} aria-hidden="true"><span className={d.radarFarm}><i />{t('dash.yourFarm')}</span></div>
            {risk.length === 0 ? <p className={s.muted}>{t('dash.noRegion')}</p> : (
              <ul className={d.risks}>
                {DISEASE_IDS.map((id) => {
                  const r = risk.find((x) => x.disease === id);
                  if (!r) return null;
                  const pct = Math.max(6, Math.round((r.probability || 0) * 100));
                  return (
                    <li key={id} className={LEVEL_CLS[r.riskLevel]}>
                      <div className={d.riskTop}>
                        <span className={d.riskName}><i />{diseaseName(pick, diseases, id)}</span>
                        <span className={d.riskLevel}>{t(`risk.${r.riskLevel}`)}</span>
                      </div>
                      <div className={d.track}><b style={{ width: `${pct}%` }} /></div>
                    </li>
                  );
                })}
              </ul>
            )}
          </Card>

          <Card title={t('dash.consult')} actions={next && <StatusBadge status={next.status} />}>
            {next ? (
              <>
                <div className={d.consult}>
                  <span className={d.consultAvatar} aria-hidden="true">{initials(next.doctorName)}</span>
                  <div><strong>{next.doctorName}</strong><span className={s.muted}>{t(`visit.${next.appointmentType}`)}</span></div>
                </div>
                <div className={d.when}><span>{fmtDateTime(next.scheduledAt, lang)}</span></div>
                <div className={d.btnRow}><Link to="/farmer/appointments"><Button block>{t('dash.openAppts')}</Button></Link></div>
              </>
            ) : (
              <>
                <p className={s.muted}>{t('dash.noAppt')}</p>
                <Link to="/farmer/appointments"><Button block variant="secondary">{t('appt.book')}</Button></Link>
              </>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
