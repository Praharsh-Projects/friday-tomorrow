import { z } from 'zod';

export const caseSchema = z.object({
  description: z.string().trim().min(12),
  subject: z.string().trim().min(3),
  categoryId: z.string().min(1),
});

export type CaseForm = z.infer<typeof caseSchema>;
