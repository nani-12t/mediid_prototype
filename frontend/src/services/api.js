const base = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

export async function request(path, token, options = {}) {
  const response = await fetch(base + path, {
    ...options,
    headers: { ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers }
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const validation = Array.isArray(result.detail) ? result.detail.map(item => item.msg).filter(Boolean).join('; ') : '';
    throw new Error(typeof result.detail === 'string' ? result.detail : validation || 'Request failed');
  }
  return result;
}
