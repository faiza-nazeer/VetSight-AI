
import axios from 'axios';
import { getToken } from './client';

const authHttp = axios.create({
  baseURL:
    import.meta.env.VITE_AUTH_API_BASE_URL ||
    'http://127.0.0.1:8001/api/v1',
  timeout: 60000,
});

authHttp.interceptors.request.use((config) => {
  const token = getToken();

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

authHttp.interceptors.response.use(
  (response) => response,
  (err) => {
    if (err.response?.status === 401 && getToken()) {
      window.dispatchEvent(new Event('vs:unauthorized'));
    }

    return Promise.reject(err);
  }
);

export default authHttp;
