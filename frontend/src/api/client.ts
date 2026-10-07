/**
 * Centralized API client for Audiobook Reels Studio.
 * Handles baseURL, JSON serialization, query strings, and standardized error parsing.
 */

export class ApiError extends Error {
  status: number;
  code?: string;
  details?: unknown;

  constructor(status: number, message: string, code?: string, details?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

function buildQueryString(params?: Record<string, unknown>): string {
  if (!params) return '';
  const searchParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '' && value !== 'all') {
      searchParams.append(key, String(value));
    }
  });

  const qs = searchParams.toString();
  return qs ? `?${qs}` : '';
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

  const defaultHeaders: Record<string, string> = {};
  if (!(options.body instanceof FormData)) {
    defaultHeaders['Content-Type'] = 'application/json';
  }

  const response = await fetch(url, {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options.headers,
    },
  });

  if (!response.ok) {
    let errorData: { detail?: string | { message?: string; code?: string }; message?: string; code?: string } = {};
    try {
      errorData = await response.json();
    } catch {
      // Non-JSON response
    }

    const message =
      Array.isArray(errorData.detail)
        ? errorData.detail.map((item) => item?.msg || '').filter(Boolean).join('; ')
        : typeof errorData.detail === 'string'
        ? errorData.detail
        : typeof errorData.detail === 'object' && errorData.detail?.message
        ? errorData.detail.message
        : errorData.message || response.statusText || 'Yêu cầu thất bại';

    const code =
      typeof errorData.detail === 'object' && errorData.detail?.code
        ? errorData.detail.code
        : errorData.code;

    throw new ApiError(response.status, message, code, errorData);
  }

  if (response.status === 204) {
    return {} as T;
  }

  return response.json();
}

export const apiClient = {
  get<T>(endpoint: string, query?: Record<string, unknown>, init?: RequestInit): Promise<T> {
    const qs = buildQueryString(query);
    return request<T>(`${endpoint}${qs}`, { method: 'GET', ...init });
  },

  post<T>(endpoint: string, body?: unknown, init?: RequestInit): Promise<T> {
    return request<T>(endpoint, {
      method: 'POST',
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
      ...init,
    });
  },

  put<T>(endpoint: string, body?: unknown, init?: RequestInit): Promise<T> {
    return request<T>(endpoint, {
      method: 'PUT',
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
      ...init,
    });
  },

  delete<T>(endpoint: string, init?: RequestInit): Promise<T> {
    return request<T>(endpoint, { method: 'DELETE', ...init });
  },

  upload<T>(endpoint: string, formData: FormData, init?: RequestInit): Promise<T> {
    return request<T>(endpoint, {
      method: 'POST',
      body: formData,
      ...init,
    });
  },
};
