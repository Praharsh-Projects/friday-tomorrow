import { en, sv } from './translations';

describe('translations', () => {
  it('keeps Swedish and English keys in lockstep', () => {
    expect(Object.keys(sv).sort()).toEqual(Object.keys(en).sort());
  });

  it('translates all five navigation destinations', () => {
    expect([sv['tabs.home'], sv['tabs.products'], sv['tabs.documents'], sv['tabs.inbox'], sv['tabs.support']]).toEqual([
      'Hem',
      'Produkter',
      'Dokument',
      'Inkorg',
      'Support',
    ]);
  });
});
