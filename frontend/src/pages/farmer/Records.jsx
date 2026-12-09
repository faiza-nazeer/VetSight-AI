import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ClipboardList } from 'lucide-react';
import { api } from '../../api/services';
import { useI18n } from '../../i18n/I18nContext';
import { useAsync } from '../../utils/useAsync';
import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  Field,
  Loading,
  Modal,
  PageHeader,
  Select,
  Table,
  Badge,
} from '../../components/ui';
import { districtLabel } from '../../data/punjab';
import { fmtDate } from '../../utils/format';
import { diseaseName } from '../../utils/labels';
import s from '../pages.module.css';

// Backend address (without /api/v1). Change the env name / fallback if yours is different.
const API_ORIGIN = String(
  import.meta.env.VITE_API_BASE_URL ||
    import.meta.env.VITE_API_URL ||
    'http://localhost:8000'
)
  .replace(/\/+$/, '')
  .replace(/\/api\/v1$/, '');

// Supports both backend and old mock response formats

const normalizeDisease = (value) => {
  const v = String(value || '')
    .toLowerCase()
    .trim()
    .replace(/[_\s-]+/g, '');

  const aliases = {
    pinkeye: 'pinkeye',
    pinkeyedisease: 'pinkeye',

    lsd: 'lsd',
    lumpy: 'lsd',
    lumpyskindisease: 'lsd',

    fmd: 'fmd',
    footandmouth: 'fmd',
    footandmouthdisease: 'fmd',

    ringworm: 'ringworm',
    mange: 'mange',
    healthy: 'healthy',
    normal: 'healthy',
    healthycattle: 'healthy',
  };

  return aliases[v] || v;
};

const getDisease = (r) =>
  normalizeDisease(
    r?.diagnosis?.disease ??
    r?.disease ??
    r?.predicted_disease ??
    r?.predictedDisease ??
    ''
  );


const getConfidence = (r) =>
  r?.confidence ?? r?.diagnosis?.confidence ?? null;

const getImageUrl = (r) => {
  // 1) a ready-made full link from the backend
  const direct =
    r?.diagnosis?.imageUrl ||
    r?.imageUrl ||
    r?.image_url ||
    r?.uploadedImageUrl ||
    r?.uploadedImage?.url ||
    r?.image?.url ||
    '';

  if (direct) return direct;

  // 2) otherwise build it from the saved path: uploads/cattle/xxx.jpg
  const path = r?.imagePath || r?.image_path || r?.diagnosis?.imagePath || '';

  if (!path) return '';

  if (/^https?:\/\//i.test(path)) return path;

  return `${API_ORIGIN}/${String(path).replace(/\\/g, '/').replace(/^\/+/, '')}`;
};

const getStatus = (r) =>
  r?.prediction_status || r?.predictionStatus || r?.status || '';

const getFarmId = (r) =>
  String(r?.farmId ?? '');

const getGender = (gender) => {
  if (!gender) return '';
  return String(gender).toLowerCase();
};

const getRecordDate = (record, lang) => {
  const date =
    record?.createdAt ??
    record?.created_at ??
    record?.createdAtUtc ??
    null;

  if (!date) return '–';

  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return '–';
  }

  return fmtDate(parsedDate, lang);
};

const getDiseaseDropdownLabel = (disease) => {
  const id = normalizeDisease(disease.id);

  const labels = {
    pinkeye: 'Pink Eye',
    lsd: 'Lumpy',
    fmd: 'Foot-and-Mouth',
    ringworm: 'Ringworm',
    mange: 'Mange',
    healthy: 'Healthy',
  };

  return labels[id] || disease.name?.en || disease.id;
};

export default function Records() {
  const { t, lang, pick } = useI18n();

  const {
    data,
    loading,
    error,
    reload,
  } = useAsync(async () => {
    const [farms, records, diseases] = await Promise.all([
      api.listFarms(),
      api.listRecords(),
      api.listDiseases(),
    ]);

    return { farms, records, diseases };
  }, []);

  const [farm, setFarm] = useState('');
  const [dis, setDis] = useState('');
  const [open, setOpen] = useState(null);

  const rows = useMemo(() => {
    if (!data) return [];

    return data.records.filter((r) => {
      const disease = getDisease(r);

      const matchesFarm =
        !farm || getFarmId(r) === String(farm);

      const matchesDisease =
        !dis || disease === normalizeDisease(dis);

      return matchesFarm && matchesDisease;
    });
  }, [data, farm, dis]);

  if (loading) return <Loading />;

  if (error) {
    return <ErrorState error={error} onRetry={reload} />;
  }

  const { farms, diseases } = data;

  const farmName = (id) => {
    const f = farms.find(
      (x) => String(x._id) === String(id)
    );

    return f
      ? districtLabel(f.region, lang)
      : `Farm ID: ${id}`;
  };

  const diseaseLabel = (record) => {
    const disease = getDisease(record);

    const found = diseases.find(
      (d) => normalizeDisease(d.id) === disease
    );

    return found
      ? getDiseaseDropdownLabel(found)
      : disease || '–';
  };

  return (
    <>
      <PageHeader
        title={t('nav.records')}
        subtitle={t('rec.sub')}
        actions={
          <Link to="/farmer/detect">
            <Button>{t('nav.detect')}</Button>
          </Link>
        }
      />

      <div className={s.filters}>
        <Field label={t('rec.farm')} htmlFor="ff">
          <Select
            id="ff"
            value={farm}
            onChange={(e) => setFarm(e.target.value)}
          >
            <option value="">{t('common.all')}</option>

            {farms.map((f) => (
              <option key={f._id} value={String(f._id)}>
                {f._id}
              </option>
            ))}
          </Select>
        </Field>

        <Field label={t('rec.disease')} htmlFor="fd">
          <Select
            id="fd"
            value={dis}
            onChange={(e) => setDis(e.target.value)}
          >
            <option value="">{t('common.all')}</option>

            {diseases.map((d) => {
              const normalizedId = normalizeDisease(d.id);

              return (
                <option key={d.id} value={normalizedId}>
                  {getDiseaseDropdownLabel(d)}
                </option>
              );
            })}
          </Select>
        </Field>
      </div>

      <Card pad={false}>
        {rows.length === 0 ? (
          <EmptyState
            icon={ClipboardList}
            title={t('rec.emptyTitle')}
            text={t('rec.emptyText')}
          />
        ) : (
          <Table>
            <thead>
              <tr>
                <th>{t('rec.date')}</th>
                <th>Image</th>
                <th>{t('rec.imageId')}</th>
                <th>Farm ID</th>
                <th>{t('rec.disease')}</th>
                <th>Confidence</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>

            <tbody>
              {rows.map((r) => {
                const disease = getDisease(r);
                const confidence = getConfidence(r);
                const status = getStatus(r);

                return (
                  <tr key={r._id}>
                    <td>
                      {getRecordDate(r, lang)}
                    </td>

                    <td>
                      {getImageUrl(r) ? (
                        <img
                          src={getImageUrl(r)}
                          alt={`Uploaded cattle image ${r.imageId ?? ''}`}
                          loading="lazy"
                          style={{
                            width: 76,
                            height: 58,
                            objectFit: 'cover',
                            borderRadius: 9,
                            border: '1px solid var(--line)',
                            display: 'block',
                          }}
                        />
                      ) : (
                        <span className={s.muted}>No image</span>
                      )}
                    </td>

                    <td dir="ltr">
                      {r.imageId ?? '–'}
                    </td>

                    <td>
                      {getFarmId(r)}
                    </td>

                    <td className={s.strong}>
                      {diseaseLabel(r)}
                    </td>

                    <td>
                      {confidence != null
                        ? `${confidence}%`
                        : '–'}
                    </td>

                    <td>
                      <Badge tone="low">
                        {status || 'Completed'}
                      </Badge>
                    </td>

                    <td>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setOpen(r)}
                      >
                        {t('common.details')}
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
        )}
      </Card>

      <Modal
        open={!!open}
        onClose={() => setOpen(null)}
        title={t('rec.detail')}
        wide
        footer={
          <Button
            variant="ghost"
            onClick={() => setOpen(null)}
          >
            {t('common.close')}
          </Button>
        }
      >
        {open && (
          <>
            <div
              className={s.row}
              style={{
                alignItems: 'flex-start',
                gap: '1.25rem',
              }}
            >
              {getImageUrl(open) && (
                <img
                  src={getImageUrl(open)}
                  alt={t('det.previewAlt')}
                  style={{
                    width: 160,
                    borderRadius: 10,
                    border: '1px solid var(--line)',
                  }}
                />
              )}

              <div style={{ flex: 1, minWidth: 220 }}>
                <h3 style={{ marginBottom: '0.3rem' }}>
                  {diseaseLabel(open)}
                </h3>

                <p className={`${s.muted} ${s.small}`}>
                  Date: {getRecordDate(open, lang)}
                </p>

                <p className={`${s.muted} ${s.small}`}>
                  Farm ID: {getFarmId(open)}
                </p>

                <p className={`${s.muted} ${s.small}`}>
                  Image ID: {open.imageId ?? '–'}
                </p>

                <p className={`${s.muted} ${s.small}`}>
                  Detection ID: {open._id ?? '–'}
                </p>

                <p className={`${s.muted} ${s.small}`}>
                  Cattle ID: {open.cattleId ?? '–'}
                </p>

                {getConfidence(open) != null && (
                  <p className={`${s.muted} ${s.small}`}>
                    Confidence: {getConfidence(open)}%
                  </p>
                )}

                <p className={`${s.muted} ${s.small}`}>
                  Status: {getStatus(open) || 'Completed'}
                </p>

                {open.gender && (
                  <p className={`${s.muted} ${s.small}`}>
                    {t('animal.gender')}:{' '}
                    {t(`gender.${getGender(open.gender)}`)}
                    {' · '}
                    {t('animal.age')}: {open.ageYears}
                    {open.weightKg != null
                      ? ` · ${t('animal.weight')}: ${open.weightKg}`
                      : ''}
                  </p>
                )}
              </div>
            </div>

            {open.treatmentInfo && (
              <p className={s.muted}>
                {open.treatmentInfo}
              </p>
            )}
          </>
        )}
      </Modal>
    </>
  );
}