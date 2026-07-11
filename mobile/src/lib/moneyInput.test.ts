import { parseSekToMinor } from './moneyInput';

describe('parseSekToMinor', () => {
  it.each([
    ['1', 100],
    ['1,50', 150],
    ['12.34', 1234],
    ['10 000', 1_000_000],
  ])('parses %s SEK into integer minor units', (input, expected) => {
    expect(parseSekToMinor(input)).toBe(expected);
  });

  it.each(['', '0', '-1', '1.234', 'hello'])('rejects unsafe amount %s', (input) => {
    expect(parseSekToMinor(input)).toBeNull();
  });
});
