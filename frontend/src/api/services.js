import http from './client';
import authHttp from './authClient';
import { api as mockApi } from './mock';

const d = (p) => p.then((r) => r.data);

// =====================================================
// AUTHENTICATION - REAL FASTAPI BACKEND (PORT 8001)
// =====================================================

// The real (FastAPI) user is also remembered locally so the demo/mock modules
// (farms, appointments, ...) can work for the same logged-in user until their real backend exists.
const REAL_USER_KEY = 'vs_real_user';
const rememberRealUser = (user) => {
  try {
    if (user) localStorage.setItem(REAL_USER_KEY, JSON.stringify(user));
  } catch {
    // Ignore storage errors
  }
};

const registerWithFastAPI = async (data) => {
  return d(authHttp.post('/auth/register', data));
};

const verifyOtpWithFastAPI = async (email, otp) => {
  const res = await d(
    authHttp.post('/auth/verify-otp', {
      email,
      otp,
    })
  );
  if (res?.user) rememberRealUser(res.user);
  return res;
};

const resendOtpWithFastAPI = async (email) => {
  return d(
    authHttp.post('/auth/resend-otp', {
      email,
    })
  );
};

const loginWithFastAPI = async (email, password) => {
  const res = await d(
    authHttp.post('/auth/login', {
      email,
      password,
    })
  );
  if (res?.user) rememberRealUser(res.user);
  return res;
};

const getMeWithFastAPI = async () => {
  const user = await d(authHttp.get('/auth/me'));
  rememberRealUser(user);
  return user;
};

// Profile, vet availability and admin user approval also use the real auth backend.
const updateProfileWithFastAPI = async (payload) => d(authHttp.patch('/users/me', payload));

const saveAvailabilityWithFastAPI = async (slots) =>
  d(authHttp.put('/users/me/availability', { availableSlots: slots }));

// Approved vets (with their future slots) from the real MongoDB users collection.
const listVetsWithFastAPI = async (region) =>
  d(authHttp.get('/users/vets', { params: region ? { region } : {} }));

// Appointments and prescriptions (real MongoDB, auth backend on port 8001).
const listAppointmentsWithFastAPI = async () => d(authHttp.get('/appointments'));

const bookAppointmentWithFastAPI = async (payload) =>
  d(authHttp.post('/appointments', payload));

const updateAppointmentWithFastAPI = async (id, payload) =>
  d(authHttp.patch(`/appointments/${id}`, payload));

const savePrescriptionWithFastAPI = async (appointmentId, payload) =>
  d(authHttp.post(`/appointments/${appointmentId}/prescription`, payload));

const listPrescriptionsWithFastAPI = async () => d(authHttp.get('/prescriptions'));

const adminUsersWithFastAPI = async () => d(authHttp.get('/admin/users'));

const adminSetUserStatusWithFastAPI = async (id, status) =>
  d(authHttp.patch(`/admin/users/${id}/status`, { status }));

const adminDeleteUserWithFastAPI = async (id) => d(authHttp.delete(`/admin/users/${id}`));

// =====================================================
// DISEASE PREDICTIONS - EXISTING FASTAPI BACKEND
// =====================================================

const normalizePrediction = (record) => ({
  _id: record._id ?? record.id,
  farmId: Number(record.farmId ?? record.farm_id),
  imageId: record.imageId ?? record.image_id,
  ageYears: record.ageYears ?? record.age_years ?? null,
  gender: String(record.gender || '').toLowerCase(),
  weightKg: record.weightKg ?? record.weight_kg ?? null,

  diagnosis: {
    disease: record.disease ?? record.predicted_disease,
    confidence: Number(record.confidence ?? 0),
    imageUrl: record.imageUrl ?? record.image_url ?? '',
    modelVersion: record.modelVersion ?? record.model_version ?? '',
  },

  prediction_status: record.prediction_status ?? 'completed',
  status: record.prediction_status ?? 'completed',
  createdAt: record.createdAt ?? record.created_at,
});

const listPredictionsWithFastAPI = async (farmId) => {
  try {
    const response = await http.get('/predictions/', {
      params: farmId ? { farm_id: farmId } : {},
    });

    const records = response.data;

    if (!Array.isArray(records)) {
      throw new Error('Invalid predictions response from server');
    }

    return records.map(normalizePrediction);
  } catch (err) {
    // If the disease backend (port 8000) is down, return an empty list so the
    // dashboard and health-records pages still open. The real reason is in the console.
    console.warn('Predictions backend (port 8000) is not available:', err?.message || err);
    return [];
  }
};

const getPredictionWithFastAPI = async (id) => {
  const response = await http.get(`/predictions/${id}`);
  return normalizePrediction(response.data);
};

// =====================================================
// IMAGE DETECTION - EXISTING FASTAPI BACKEND
// =====================================================

const detectDiseaseWithFastAPI = async (farmId, details, file) => {
  const fd = new FormData();

  fd.append('farmId', String(farmId));
  fd.append('ageYears', String(details.ageYears));
  fd.append('gender', details.gender);

  if (
    details.weightKg !== undefined &&
    details.weightKg !== null &&
    details.weightKg !== ''
  ) {
    fd.append('weightKg', String(details.weightKg));
  }

  fd.append('image', file);

  return d(http.post('/detections', fd));
};

// =====================================================
// FARMS - EXISTING FASTAPI BACKEND (SQL database, port 8000)
// =====================================================
// The disease backend keeps farms in its own SQL table. That table has a UNIQUE email per
// farm, no owner id and no animal counts. To connect farms to the logged-in user WITHOUT
// changing that backend:
//  - email   = the user's email with a unique "+tag" (name+tag@domain). Every farm gets a
//              unique email, and the part before "+" is still the user's real email.
//  - village = the animal counts, stored as "vsmeta:f=<female>;m=<male>".
// Later this should become real columns (ownerId, femaleCount, maleCount).

const baseEmail = (email) => {
  const [local = '', domain = ''] = String(email || '').trim().toLowerCase().split('@');
  return `${local.split('+')[0]}@${domain}`;
};

const getCurrentUser = async () => {
  try {
    const saved = JSON.parse(localStorage.getItem(REAL_USER_KEY) || 'null');
    if (saved && saved.email) return saved;
  } catch {
    // Ignore storage errors
  }
  return getMeWithFastAPI();
};

const encodeCounts = (female, male) => `vsmeta:f=${female};m=${male}`;

const decodeCounts = (text) => {
  const hit = /f=(\d+);m=(\d+)/.exec(String(text || ''));
  return hit
    ? { femaleCount: Number(hit[1]), maleCount: Number(hit[2]) }
    : { femaleCount: 0, maleCount: 0 };
};

const asUtcIso = (value) => {
  if (!value) return value;
  const text = String(value);
  return /[zZ]$|[+-]\d\d:?\d\d$/.test(text) ? text : `${text}Z`;
};

const toFrontendFarm = (farm, user) => {
  const counts = decodeCounts(farm.village);
  return {
    _id: farm.id,
    ownerId: user._id,
    region: farm.district,
    address: farm.address || '',
    ...counts,
    cattleCount: counts.femaleCount + counts.maleCount,
    createdAt: asUtcIso(farm.created_at),
  };
};

const invalidInput = () => {
  const err = new Error('invalid_input');
  err.code = 'invalid_input';
  return err;
};

const listFarmsWithFastAPI = async () => {
  const user = await getCurrentUser();
  const mine = baseEmail(user.email);
  const response = await http.get('/farms/');
  const farms = Array.isArray(response.data) ? response.data : [];
  return farms.filter((f) => baseEmail(f.email) === mine).map((f) => toFrontendFarm(f, user));
};

const saveFarmWithFastAPI = async (p) => {
  const female = Number(p.femaleCount);
  const male = Number(p.maleCount);
  const address = String(p.address || '').trim();

  if (
    !p.region ||
    address.length < 5 ||
    !Number.isInteger(female) ||
    !Number.isInteger(male) ||
    female < 0 ||
    male < 0
  ) {
    throw invalidInput();
  }

  const user = await getCurrentUser();

  // Edit an existing farm
  if (p._id) {
    const updated = await d(
      http.put(`/farms/${p._id}`, {
        district: p.region,
        address,
        village: encodeCounts(female, male),
      })
    );
    return toFrontendFarm(updated, user);
  }

  // Create a new farm
  const [local, domain] = baseEmail(user.email).split('@');
  const tag = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
  const ownerName = String(user.name || 'Farmer').trim();
  const phone = String(user.phone || '').trim();

  const created = await d(
    http.post('/farms/', {
      farm_name: `${ownerName} farm`.slice(0, 150),
      owner_name: ownerName.length >= 2 ? ownerName.slice(0, 150) : 'Farmer',
      email: `${local}+f${tag}@${domain}`,
      phone: phone.length >= 7 ? phone.slice(0, 20) : '0000000',
      province: 'Punjab',
      district: p.region,
      address,
      village: encodeCounts(female, male),
    })
  );
  return toFrontendFarm(created, user);
};

const deleteFarmWithFastAPI = async (id) => {
  await http.delete(`/farms/${id}`);
  return { ok: true };
};

// =====================================================
// API EXPORT
// =====================================================

export const api = {
  ...mockApi,

  // Real authentication
  register: registerWithFastAPI,
  verifyOtp: verifyOtpWithFastAPI,
  resendOtp: resendOtpWithFastAPI,
  login: loginWithFastAPI,
  me: getMeWithFastAPI,
  updateProfile: updateProfileWithFastAPI,
  saveAvailability: saveAvailabilityWithFastAPI,
  listVets: listVetsWithFastAPI,
  listAppointments: listAppointmentsWithFastAPI,
  bookAppointment: bookAppointmentWithFastAPI,
  updateAppointment: updateAppointmentWithFastAPI,
  savePrescription: savePrescriptionWithFastAPI,
  listPrescriptions: listPrescriptionsWithFastAPI,
  adminUsers: adminUsersWithFastAPI,
  adminSetUserStatus: adminSetUserStatusWithFastAPI,
  adminDeleteUser: adminDeleteUserWithFastAPI,

  // Farms (disease backend SQL database)
  listFarms: listFarmsWithFastAPI,
  saveFarm: saveFarmWithFastAPI,
  deleteFarm: deleteFarmWithFastAPI,

  // Existing disease integration
  detectDisease: detectDiseaseWithFastAPI,
  listRecords: listPredictionsWithFastAPI,
  listPredictions: listPredictionsWithFastAPI,
  getPrediction: getPredictionWithFastAPI,
};

// Other modules still use mock APIs.
// Authentication and disease predictions use FastAPI.

export const USE_MOCK = true;
export const USE_MOCK_AUTH = false;
export const USE_FASTAPI_PREDICTIONS = true;