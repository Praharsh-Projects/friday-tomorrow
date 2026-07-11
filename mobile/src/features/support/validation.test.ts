import { caseSchema } from './validation';

describe('caseSchema', () => {
  it('requires a reviewed category, subject, and meaningful description', () => {
    expect(
      caseSchema.safeParse({
        categoryId: 'payments',
        subject: 'Question about my payment',
        description: 'I need help understanding the amount on my next payment.',
      }).success,
    ).toBe(true);
  });

  it('prevents sending an incomplete AI suggestion', () => {
    expect(caseSchema.safeParse({ categoryId: '', subject: '', description: 'Too short' }).success).toBe(false);
  });
});
