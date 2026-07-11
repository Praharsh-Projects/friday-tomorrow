import { loginSchema } from './validation';

describe('loginSchema', () => {
  it('accepts the deterministic demo credentials', () => {
    expect(loginSchema.safeParse({ email: 'demo@tomorrow.se', pin: '1978' }).success).toBe(true);
  });

  it.each([
    { email: 'not-an-email', pin: '1978' },
    { email: 'demo@tomorrow.se', pin: '123' },
    { email: 'demo@tomorrow.se', pin: '12a4' },
  ])('rejects invalid credentials %#', (values) => {
    expect(loginSchema.safeParse(values).success).toBe(false);
  });
});
