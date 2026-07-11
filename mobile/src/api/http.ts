import { Platform } from 'react-native';

import type { ApiErrorEnvelope } from './types';

const fallbackUrl = Platform.OS === 'android' ? 'http://10.0.2.2:8000' : 'http://127.0.0.1:8000';
export const API_BASE_URL = (process.env.EXPO_PUBLIC_API_URL || fallbackUrl).replace(/\/$/, '');

let accessToken: string | null = null;
let apiLanguage: 'sv' | 'en' = 'en';
let recoverSession: (() => Promise<boolean>) | null = null;
let recoveryInFlight: Promise<boolean> | null = null;

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string;
  readonly fieldErrors: Record<string, string[]> | undefined;

  constructor(status: number, payload: Partial<ApiErrorEnvelope>) {
    super(payload.message || 'Something went wrong.');
    this.name = 'ApiError';
    this.status = status;
    this.code = payload.code || 'unexpected_error';
    this.requestId = payload.requestId || 'unknown';
    this.fieldErrors = payload.fieldErrors;
  }
}

export function configureSession(options: {
  token: string | null;
  recover: (() => Promise<boolean>) | null;
}): void {
  accessToken = options.token;
  recoverSession = options.recover;
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function setApiLanguage(language: 'sv' | 'en'): void {
  apiLanguage = language;
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  authenticated?: boolean;
  retryAuth?: boolean;
}

async function parseError(response: Response): Promise<ApiError> {
  let payload: Partial<ApiErrorEnvelope> = {};
  try {
    payload = (await response.json()) as Partial<ApiErrorEnvelope>;
  } catch {
    payload = { message: response.statusText };
  }
  return new ApiError(response.status, payload);
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const authenticated = options.authenticated !== false;
  const { body, authenticated: _authenticated, retryAuth: _retryAuth, ...fetchOptions } = options;
  const headers = new Headers(options.headers);
  headers.set('Accept', 'application/json');
  headers.set('Accept-Language', apiLanguage);
  headers.set('X-Client-Platform', Platform.OS === 'web' ? 'web' : 'native');
  if (body !== undefined) headers.set('Content-Type', 'application/json');
  if (authenticated && accessToken) headers.set('Authorization', `Bearer ${accessToken}`);

  let response: Response;
  try {
    const init: RequestInit = {
      ...fetchOptions,
      headers,
      credentials: 'include',
    };
    if (body !== undefined) init.body = JSON.stringify(body);
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiError(0, {
      code: 'network_error',
      message: 'Unable to reach the service.',
      requestId: 'offline',
    });
  }

  if (
    response.status === 401 &&
    authenticated &&
    options.retryAuth !== false &&
    recoverSession
  ) {
    recoveryInFlight ??= recoverSession().finally(() => {
      recoveryInFlight = null;
    });
    if (await recoveryInFlight) {
      return apiRequest<T>(path, { ...options, retryAuth: false });
    }
  }

  if (!response.ok) throw await parseError(response);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function apiFile(path: string): Promise<Response> {
  const headers = new Headers({ Accept: 'application/pdf' });
  headers.set('Accept-Language', apiLanguage);
  headers.set('X-Client-Platform', Platform.OS === 'web' ? 'web' : 'native');
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { headers, credentials: 'include' });
  } catch {
    throw new ApiError(0, {
      code: 'network_error',
      message: 'Unable to reach the service.',
      requestId: 'offline',
    });
  }

  if (response.status === 401 && recoverSession) {
    recoveryInFlight ??= recoverSession().finally(() => {
      recoveryInFlight = null;
    });
    if (await recoveryInFlight) return apiFile(path);
  }
  if (!response.ok) throw await parseError(response);
  return response;
}

export function currentAccessToken(): string | null {
  return accessToken;
}
