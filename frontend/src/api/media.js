const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8080/api/';

const MEDIA_ORIGIN = API_URL.replace(/\/api\/?$/, '');

export const mediaUrl = (path) => {
  if (!path) return path;
  if (path.startsWith('http')) return path;
  return `${MEDIA_ORIGIN}${path}`;
};
