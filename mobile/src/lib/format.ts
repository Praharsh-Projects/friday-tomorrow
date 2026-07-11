import type { Language } from '@/src/api/types';

function locale(language: Language): string {
  return language === 'sv' ? 'sv-SE' : 'en-SE';
}

export function formatMoney(minor: number, language: Language, currency = 'SEK'): string {
  return new Intl.NumberFormat(locale(language), {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  }).format(minor / 100);
}

export function formatDate(value: string | null | undefined, language: Language): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat(locale(language), {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date);
}

export function formatTime(value: string, language: Language): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat(locale(language), {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export function formatRate(basisPoints: number, language: Language): string {
  return new Intl.NumberFormat(locale(language), {
    style: 'percent',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(basisPoints / 10_000);
}

export function formatDetailLabel(key: string): string {
  const spaced = key.replace(/([a-z0-9])([A-Z])/g, '$1 $2').replace(/[_-]+/g, ' ');
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

export function formatDetailValue(key: string, value: unknown, language: Language): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'boolean') {
    return value ? (language === 'sv' ? 'Ja' : 'Yes') : language === 'sv' ? 'Nej' : 'No';
  }
  if (typeof value === 'number' && /minor$/i.test(key)) return formatMoney(value, language);
  if (typeof value === 'number') return new Intl.NumberFormat(locale(language)).format(value);
  if (typeof value === 'string') return value;
  return JSON.stringify(value);
}
