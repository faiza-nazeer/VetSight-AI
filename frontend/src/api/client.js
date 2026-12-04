
import axios from 'axios';

export const TOKEN_KEY = 'vs_token';

export const getToken = () => {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
};

export const setToken = (t) => {
  try {
    if (t) localStorage.setItem(TOKEN_KEY, t);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Ignore storage errors
  }
};

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 60000,
});

http.interceptors.request.use((config) => {
  const token = getToken();

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

http.interceptors.response.use(
  (response) => response,
  (err) => {
    if (err.response?.status === 401 && getToken()) {
      window.dispatchEvent(new Event('vs:unauthorized'));
    }

    return Promise.reject(err);
  }
);

export function errorInfo(err) {
  if (err?.code && !err.response) {
    return { code: err.code, message: err.message };
  }

  const detail = err?.response?.data?.detail;

  if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
    return {
      code: detail.code,
      message: detail.message,
    };
  }

  if (Array.isArray(detail)) {
    return {
      code: 'invalid_input',
      message: detail.map((x) => x.msg).join(', '),
    };
  }

  if (typeof detail === 'string') {
    return { code: undefined, message: detail };
  }

  if (err?.code === 'ERR_NETWORK') {
    return { code: 'network', message: err.message };
  }

  return {
    code: undefined,
    message: err?.message,
  };
}

export default http;
