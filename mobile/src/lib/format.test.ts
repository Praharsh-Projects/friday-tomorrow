import { formatDate, formatDetailLabel, formatDetailValue, formatMoney, formatRate } from './format';

describe('format helpers', () => {
  it('formats integer minor units without floating point drift', () => {
    expect(formatMoney(12_345_00, 'sv')).toContain('12 345');
    expect(formatMoney(12_345_00, 'en')).toContain('12 345');
  });

  it('formats basis points as a percentage', () => {
    expect(formatRate(425, 'en')).toMatch(/4[,.]25/);
  });

  it('renders domain details honestly', () => {
    expect(formatDetailLabel('depositProtection')).toBe('Deposit Protection');
    expect(formatDetailValue('depositProtection', true, 'en')).toBe('Yes');
    expect(formatDetailValue('goalMinor', 500_000_00, 'en')).toContain('500 000');
  });

  it('does not render an invalid date', () => {
    expect(formatDate('not-a-date', 'sv')).toBe('—');
  });
});
