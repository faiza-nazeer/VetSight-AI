
import http from './client';
import { api as mockApi } from './mock';

const d = (p) => p.then((r) => r.data);

// =====================================================
// FASTAPI: DISEASE PREDICTIONS
// =====================================================

// Convert backend response into the structure
// currently expected by Records.jsx.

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

// GET ALL PREDICTIONS
// Optional farmId filter.

const listPredictionsWithFastAPI = async (farmId) => {
  const response = await http.get('/predictions/', {
    params: farmId ? { farm_id: farmId } : {},
  });

  const records = response.data;

  if (!Array.isArray(records)) {
    throw new Error('Invalid predictions response from server');
  }

  return records.map(normalizePrediction);
};

// GET SINGLE PREDICTION

const getPredictionWithFastAPI = async (id) => {
  const response = await http.get(`/predictions/${id}`);
  return normalizePrediction(response.data);
};

// =====================================================
// FASTAPI: IMAGE DETECTION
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

  return d(
    http.post('/detections', fd)
  );
};

// =====================================================
// API EXPORT
// =====================================================

// Other modules still use mock APIs for now.
// Predictions and image detection use FastAPI.

export const api = {
  ...mockApi,

  detectDisease: detectDiseaseWithFastAPI,

  listRecords: listPredictionsWithFastAPI,

  listPredictions: listPredictionsWithFastAPI,

  getPrediction: getPredictionWithFastAPI,
};

export const USE_MOCK = true;
export const USE_FASTAPI_PREDICTIONS = true;
