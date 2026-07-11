import { Platform } from 'react-native';

import { apiRequest, configureSession, setAccessToken, setApiLanguage } from './http';

describe('apiRequest', () => {
  const fetchMock = jest.fn();

  beforeEach(() => {
    fetchMock.mockReset();
    global.fetch = fetchMock as typeof fetch;
    configureSession({ token: null, recover: null });
    setAccessToken(null);
    setApiLanguage('sv');
  });

  it('sends localization and platform metadata on every request', async () => {
    fetchMock.mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ items: [] }),
    });

    await apiRequest('/v1/products');
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    const headers = init.headers as Headers;
    expect(headers.get('Accept-Language')).toBe('sv');
    expect(headers.get('X-Client-Platform')).toBe(Platform.OS === 'web' ? 'web' : 'native');
    expect(init.credentials).toBe('include');
  });

  it('retries once after a shared session recovery', async () => {
    const recover = jest.fn(async () => {
      setAccessToken('renewed-token');
      return true;
    });
    configureSession({ token: 'expired-token', recover });
    fetchMock
      .mockResolvedValueOnce({ ok: false, status: 401, statusText: 'Unauthorized', json: async () => ({ code: 'expired', message: 'Expired', requestId: 'a' }) })
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ id: 'user' }) });

    await expect(apiRequest('/v1/me')).resolves.toEqual({ id: 'user' });
    expect(recover).toHaveBeenCalledTimes(1);
    const retryHeaders = fetchMock.mock.calls[1]?.[1]?.headers as Headers;
    expect(retryHeaders.get('Authorization')).toBe('Bearer renewed-token');
  });

  it('normalizes transport failures for offline UI', async () => {
    fetchMock.mockRejectedValue(new TypeError('network down'));
    await expect(apiRequest('/v1/products')).rejects.toMatchObject({
      code: 'network_error',
      status: 0,
      requestId: 'offline',
    });
  });
});
