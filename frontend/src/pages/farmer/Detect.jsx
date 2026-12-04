
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  CheckCircle2,
  ImageUp,
  MessageCircle,
  ScanSearch,
  TriangleAlert,
  ClipboardList,
  CalendarDays,
  Activity,
  Weight,
  Venus,
  Clock3,
  ShieldCheck
} from 'lucide-react';

import { api } from '../../api/services';
import { useI18n } from '../../i18n/I18nContext';
import { useAsync } from '../../utils/useAsync';

import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Field,
  Input,
  Loading,
  Modal,
  PageHeader,
  Select
} from '../../components/ui';

import { useApiError } from '../../utils/useApiError';
import { districtLabel } from '../../data/punjab';
import { GENDERS } from '../../data/breeds';

import s from '../pages.module.css';
import d from './detect.module.css';

const OK_TYPES = ['image/png', 'image/jpeg', 'image/jpg'];
const MAX = 10 * 1024 * 1024;


// =====================================================
// HELPERS
// =====================================================

const getDiseaseName = (result) => {
  return (
    result?.disease ||
    result?.diagnosis?.disease ||
    result?.predicted_disease ||
    result?.predictedDisease ||
    'Unknown'
  );
};

const getDetectionId = (result) => {
  return (
    result?._id ||
    result?.detectionId ||
    result?.id ||
    result?.diagnosis?._id ||
    'N/A'
  );
};

const getConfidence = (result) => {
  const value =
    result?.confidence ??
    result?.diagnosis?.confidence ??
    0;

  return Number(value);
};

const getDiseaseInfo = (diseases, result, pick) => {
  if (!result) return null;

  const diseaseName = getDiseaseName(result);

  return diseases.find((item) => {
    const names = [
      item.id,
      item.name?.en,
      item.name?.ur,
      typeof item.name === 'string' ? item.name : null
    ];

    return names.some(
      (name) =>
        String(name || '').toLowerCase().trim() ===
        String(diseaseName).toLowerCase().trim()
    );
  }) || diseases.find(
    (item) => item.id === result?.diagnosis?.disease
  ) || null;
};


// =====================================================
// MAIN COMPONENT
// =====================================================

export default function Detect() {

  const { t, lang, pick } = useI18n();
  const onError = useApiError();
  const loc = useLocation();

  const input = useRef(null);

  // ---------------------------------------------------
  // INITIAL DATA
  // ---------------------------------------------------

  const {
    data,
    loading,
    error,
    reload
  } = useAsync(async () => {

    const [farms, diseases] = await Promise.all([
      api.listFarms(),
      api.listDiseases()
    ]);

    return { farms, diseases };

  }, []);

  // ---------------------------------------------------
  // FORM STATES
  // ---------------------------------------------------

  const [farmId, setFarmId] = useState(
    loc.state?.farmId || ''
  );

  const [gender, setGender] = useState('female');
  const [ageYears, setAgeYears] = useState('');
  const [weightKg, setWeightKg] = useState('');

  const [errs, setErrs] = useState({});
  const [formOpen, setFormOpen] = useState(false);

  // ---------------------------------------------------
  // IMAGE STATES
  // ---------------------------------------------------

  const [file, setFile] = useState(null);
  const [fileError, setFileError] = useState('');
  const [over, setOver] = useState(false);

  // ---------------------------------------------------
  // DETECTION STATES
  // ---------------------------------------------------

  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [vets, setVets] = useState([]);

  // ---------------------------------------------------
  // IMAGE PREVIEW
  // ---------------------------------------------------

  const previewUrl = useMemo(
    () => (file ? URL.createObjectURL(file) : ''),
    [file]
  );

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  // ---------------------------------------------------
  // DEFAULT FARM
  // ---------------------------------------------------

  useEffect(() => {

    if (data && !farmId && data.farms[0]) {
      setFarmId(data.farms[0]._id);
    }

  }, [data, farmId]);

  // ---------------------------------------------------
  // LOADING / ERROR
  // ---------------------------------------------------

  if (loading) return <Loading />;

  if (error) {
    return <ErrorState error={error} onRetry={reload} />;
  }

  const { farms, diseases } = data;

  if (farms.length === 0) {

    return (
      <>
        <PageHeader title={t('nav.detect')} />

        <Card>
          <EmptyState
            icon={ScanSearch}
            title={t('det.needFarmTitle')}
            text={t('det.needFarmText')}
            action={
              <Link to="/farmer/farm">
                <Button>{t('farm.add')}</Button>
              </Link>
            }
          />
        </Card>
      </>
    );
  }

  const farm = farms.find(
    (f) => Number(f._id) === Number(farmId)
  );

  // ---------------------------------------------------
  // IMAGE SELECTION
  // ---------------------------------------------------

  const choose = (selectedFile) => {

    setResult(null);
    setFileError('');

    if (!selectedFile) return;

    if (!OK_TYPES.includes(selectedFile.type)) {
      setFileError(t('det.badType'));
      setFile(null);
      return;
    }

    if (selectedFile.size > MAX) {
      setFileError(t('det.tooBig'));
      setFile(null);
      return;
    }

    setFile(selectedFile);
  };

  // ---------------------------------------------------
  // DISEASE DETECTION
  // ---------------------------------------------------

  const analyze = async () => {

    const e = {};
    const age = Number(ageYears);

    if (
      ageYears === '' ||
      !(age >= 0 && age <= 30)
    ) {
      e.ageYears = t('animal.errAge');
    }

    if (
      weightKg !== '' &&
      !(Number(weightKg) > 0)
    ) {
      e.weightKg = t('animal.errWeight');
    }

    setErrs(e);

    if (Object.keys(e).length) return;

    if (!file) {
      setFileError(t('det.noFile'));
      return;
    }

    setFormOpen(false);
    setBusy(true);
    setResult(null);
    setVets([]);

    try {

      const res = await api.detectDisease(
        Number(farmId),
        {
          ageYears,
          gender,
          weightKg
        },
        file
      );

      setResult(res);

      if (res?.outOfScope) {

        const availableVets = await api.listVets(
          farm?.region
        );

        setVets(availableVets.slice(0, 3));
      }

    } catch (err) {

      onError(err);

    } finally {

      setBusy(false);
    }
  };

  // ---------------------------------------------------
  // RESULT INFORMATION
  // ---------------------------------------------------

  const info = result && !result.outOfScope
    ? getDiseaseInfo(diseases, result, pick)
    : null;

  const diseaseName = result
    ? getDiseaseName(result)
    : '';

  const healthy =
    info?.kind === 'healthy' ||
    ['healthy', 'normal', 'healthy cattle'].includes(
      diseaseName.toLowerCase().trim()
    );

  const confidence = result
    ? getConfidence(result)
    : 0;

  const detectionId = result
    ? getDetectionId(result)
    : 'N/A';

  const healthRecordId =
    result?._id ||
    result?.detectionId ||
    result?.id;

  const resultAge =
    result?.ageYears ?? ageYears;

  const resultGender =
    result?.gender ?? gender;

  const resultWeight =
    result?.weightKg ?? weightKg;

  // ===================================================
  // UI
  // ===================================================

  return (
    <>

      <PageHeader
        title={t('nav.detect')}
        subtitle={t('det.sub')}
      />

      <Alert tone="info">
        {t('det.disclaimer')}
      </Alert>

      {/* =============================================
          IMAGE UPLOAD SECTION
      ============================================= */}

      <Card>

        <div
          className={`${d.drop} ${over ? d.dropOn : ''}`}
          role="button"
          tabIndex={0}

          onClick={() => input.current?.click()}

          onKeyDown={(e) => {
            if (
              e.key === 'Enter' ||
              e.key === ' '
            ) {
              e.preventDefault();
              input.current?.click();
            }
          }}

          onDragOver={(e) => {
            e.preventDefault();
            setOver(true);
          }}

          onDragLeave={() => setOver(false)}

          onDrop={(e) => {
            e.preventDefault();
            setOver(false);
            choose(e.dataTransfer.files?.[0]);
          }}
        >

          <ImageUp
            size={34}
            color="var(--green-700)"
            aria-hidden="true"
          />

          <p
            className={s.strong}
            style={{ color: 'var(--ink)' }}
          >
            {t('det.drop')}
          </p>

          <p>{t('det.formats')}</p>

          <input
            ref={input}
            className={d.hidden}
            type="file"
            accept="image/png,image/jpeg"
            tabIndex={-1}

            onChange={(e) => {
              choose(e.target.files?.[0]);
              e.target.value = '';
            }}
          />

        </div>

        {fileError && (
          <p
            role="alert"
            style={{
              color: 'var(--risk-high)',
              fontWeight: 600
            }}
          >
            {fileError}
          </p>
        )}

        {/* IMAGE PREVIEW */}

        {file && (

          <div
            className={d.preview}
            style={{ marginTop: '1rem' }}
          >

            <img
              src={previewUrl}
              alt={t('det.previewAlt')}
            />

            <div>

              <div className={s.strong}>
                {file.name}
              </div>

              <div className={`${s.muted} ${s.small}`}>
                {(file.size / 1024 / 1024).toFixed(2)} MB
              </div>

              <div
                className={s.row}
                style={{ marginTop: '0.6rem' }}
              >

                <Button
                  onClick={() => {
                    setErrs({});
                    setFormOpen(true);
                  }}
                  loading={busy}
                  icon={ScanSearch}
                >
                  {t('det.analyze')}
                </Button>

                <Button
                  variant="ghost"
                  disabled={busy}
                  onClick={() => {
                    setFile(null);
                    setResult(null);
                    setFileError('');
                  }}
                >
                  {t('common.remove')}
                </Button>

              </div>

            </div>

          </div>
        )}

        {/* LOADING */}

        {busy && (

          <div
            className={d.analyzing}
            style={{ marginTop: '1rem' }}
            role="status"
          >
            <span className="sr-only">
              {t('common.loading')}
            </span>

            {t('det.analyzing')}

          </div>
        )}

      </Card>


      {/* =============================================
          OUT OF SCOPE RESULT
      ============================================= */}

      {result?.outOfScope && (

        <div style={{ marginTop: '1.25rem' }}>

          <Card title={t('det.noMatchTitle')}>

            <Alert
              tone="warn"
              title={t(`det.reason.${result.reason}`)}
            >
              {t('det.noMatchText')}
            </Alert>

            <h4>{t('det.suggestedVets')}</h4>

            {vets.map((v) => (

              <div
                key={v._id}
                className={d.vetRow}
              >

                <div>

                  <div className={s.strong}>
                    {v.name}
                  </div>

                  <div className={`${s.muted} ${s.small}`}>
                    {v.specialty} ·
                    {' '}
                    {districtLabel(
                      v.location?.region,
                      lang
                    )}

                    {v.distanceKm != null
                      ? ` · ${v.distanceKm} km`
                      : ''}
                  </div>

                </div>

                <Link
                  to="/farmer/appointments"
                  state={{ vetId: v._id, farmId }}
                >
                  <Button size="sm">
                    {t('appt.book')}
                  </Button>
                </Link>

              </div>

            ))}

          </Card>

        </div>
      )}


      {/* =============================================
          DISEASE DETECTION RESULT
      ============================================= */}

      {result && !result.outOfScope && (

        <div
          style={{
            marginTop: '1.5rem',
            display: 'grid',
            gap: '1rem'
          }}
        >

          <Card>

            {/* RESULT HEADER */}

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: '0.75rem'
              }}
            >

              <div>

                <div
                  className={`${s.muted} ${s.small}`}
                  style={{ marginBottom: '0.35rem' }}
                >
                  DISEASE DETECTION RESULT
                </div>

                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    fontWeight: 700
                  }}
                >

                  <CheckCircle2
                    size={18}
                    color="var(--green-700)"
                  />

                  Completed

                </div>

              </div>

              <Badge tone={healthy ? 'low' : 'wheat'}>

                {healthy ? (
                  <>
                    <ShieldCheck size={14} />
                    Healthy
                  </>
                ) : (
                  <>
                    <TriangleAlert size={14} />
                    Disease Detected
                  </>
                )}

              </Badge>

            </div>

            <div
              style={{
                borderTop: '1px solid var(--border)',
                margin: '1rem 0'
              }}
            />

            {/* DISEASE NAME */}

            <div
              className={`${s.muted} ${s.small}`}
              style={{ marginBottom: '0.4rem' }}
            >
              Prediction Result
            </div>

            <h2
              className={d.name}
              style={{ marginTop: 0 }}
            >
              {info ? pick(info.name) : diseaseName}
            </h2>

            {/* CONFIDENCE */}

            <div
              style={{
                marginTop: '1rem',
                padding: '1rem',
                borderRadius: '12px',
                background: 'var(--surface-2, #f5f7f5)'
              }}
            >

              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  marginBottom: '0.6rem'
                }}
              >

                <span className={s.muted}>
                  Confidence
                </span>

                <strong
                  style={{
                    fontSize: '1.6rem',
                    color: 'var(--green-700)'
                  }}
                >
                  {confidence.toFixed(2)}%
                </strong>

              </div>

              <div
                style={{
                  height: '9px',
                  background: 'var(--border)',
                  borderRadius: '20px',
                  overflow: 'hidden'
                }}
              >

                <div
                  style={{
                    width: `${Math.min(100, Math.max(0, confidence))}%`,
                    height: '100%',
                    background: 'var(--green-700)',
                    borderRadius: '20px',
                    transition: 'width 0.5s ease'
                  }}
                />

              </div>

            </div>

            {/* DETECTION ID */}

            <div
              style={{
                marginTop: '1rem',
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem'
              }}
            >

              <ClipboardList
                size={17}
                color="var(--green-700)"
              />

              <span className={s.muted}>
                Detection ID:
              </span>

              <strong dir="ltr">
                #{detectionId}
              </strong>

            </div>

          </Card>


          {/* =========================================
              ANIMAL DETAILS
          ========================================= */}

          <Card title="Animal Information">

            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(145px, 1fr))',
                gap: '0.85rem'
              }}
            >

              <div style={detailBox}>

                <Clock3
                  size={19}
                  color="var(--green-700)"
                />

                <div className={s.muted}>
                  Animal Age
                </div>

                <strong>
                  {Number(resultAge).toLocaleString()} Years
                </strong>

              </div>

              <div style={detailBox}>

                <Venus
                  size={19}
                  color="var(--green-700)"
                />

                <div className={s.muted}>
                  Gender
                </div>

                <strong>
                  {resultGender
                    ? resultGender.charAt(0).toUpperCase() +
                      resultGender.slice(1)
                    : 'N/A'}
                </strong>

              </div>

              <div style={detailBox}>

                <Weight
                  size={19}
                  color="var(--green-700)"
                />

                <div className={s.muted}>
                  Weight
                </div>

                <strong>
                  {resultWeight !== '' &&
                  resultWeight !== null &&
                  resultWeight !== undefined
                    ? `${resultWeight} kg`
                    : 'Not provided'}
                </strong>

              </div>

            </div>

          </Card>


          {/* =========================================
              RECOMMENDED ACTIONS
          ========================================= */}

          <Card title="Recommended Actions">

            <div
              style={{
                display: 'grid',
                gap: '0.75rem'
              }}
            >

              {/* ALWAYS SHOW HEALTH RECORDS */}

              <Link
                to="/farmer/records"
                style={{ textDecoration: 'none' }}
              >

                <Button
                  block
                  icon={ClipboardList}
                >
                  View Health Records
                </Button>

              </Link>


              {/* ONLY SHOW WHEN DISEASE DETECTED */}

              {!healthy && (

                <>

                  <Link
                    to="/farmer/chatbot"
                    style={{ textDecoration: 'none' }}
                  >

                    <Button
                      block
                      variant="secondary"
                      icon={MessageCircle}
                    >
                      Ask AI Chatbot
                    </Button>

                  </Link>


                  <Link
                    to="/farmer/appointments"
                    state={{
                      farmId,
                      healthRecordId
                    }}
                    style={{ textDecoration: 'none' }}
                  >

                    <Button
                      block
                      variant="secondary"
                      icon={CalendarDays}
                    >
                      Book Appointment
                    </Button>

                  </Link>

                </>
              )}

            </div>

          </Card>

        </div>
      )}


      {/* =============================================
          ANIMAL DETAILS MODAL
      ============================================= */}

      <Modal

        open={formOpen}

        onClose={() => setFormOpen(false)}

        title={t('det.detailsTitle')}

        footer={

          <>

            <Button
              variant="ghost"
              onClick={() => setFormOpen(false)}
            >
              {t('common.cancel')}
            </Button>

            <Button
              onClick={analyze}
              loading={busy}
              icon={ScanSearch}
            >
              {t('det.startCheck')}
            </Button>

          </>

        }
      >

        <p
          className={s.muted}
          style={{ marginTop: 0 }}
        >
          {t('det.detailsSub')}
        </p>


        {/* FARM SELECTION */}

        <Field
          label="Select Farm"
          htmlFor="det-farm"
        >

          <Select
            id="det-farm"
            value={String(farmId)}

            onChange={(e) => {
              setFarmId(e.target.value);
              setResult(null);
            }}
          >

            {farms.map((f) => (

              <option
                key={f._id}
                value={String(f._id)}
              >
                {f.name || `Farm #${f._id}`}
              </option>

            ))}

          </Select>

        </Field>


        {/* GENDER */}

        <Field label={t('animal.gender')}>

          <div
            className={s.chips}
            role="radiogroup"
            aria-label={t('animal.gender')}
          >

            {GENDERS.map((g) => (

              <button
                key={g}
                type="button"
                role="radio"
                aria-checked={gender === g}
                aria-pressed={gender === g}
                className={s.chip}

                onClick={() => {
                  setGender(g);
                  setResult(null);
                }}
              >

                {t(`gender.${g}`)}

              </button>

            ))}

          </div>

        </Field>


        {/* AGE AND WEIGHT */}

        <div
          className={s.row}
          style={{ alignItems: 'flex-start' }}
        >

          <Field
            label={t('animal.age')}
            htmlFor="det-age"
            required
            error={errs.ageYears}
          >

            <Input
              id="det-age"
              type="number"
              min="0"
              max="30"
              step="0.5"
              inputMode="decimal"
              value={ageYears}

              onChange={(e) => {
                setAgeYears(e.target.value);
                setResult(null);
              }}

              invalid={!!errs.ageYears}
            />

          </Field>


          <Field
            label={t('animal.weight')}
            htmlFor="det-weight"
            error={errs.weightKg}
          >

            <Input
              id="det-weight"
              type="number"
              min="1"
              inputMode="decimal"
              value={weightKg}

              onChange={(e) => {
                setWeightKg(e.target.value);
                setResult(null);
              }}

              invalid={!!errs.weightKg}
            />

          </Field>

        </div>

      </Modal>

    </>
  );
}


// =====================================================
// REUSABLE DETAIL BOX STYLE
// =====================================================

const detailBox = {
  display: 'flex',
  flexDirection: 'column',
  gap: '0.45rem',
  padding: '1rem',
  border: '1px solid var(--border)',
  borderRadius: '12px',
  minWidth: 0
};
