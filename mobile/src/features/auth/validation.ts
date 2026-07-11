import { z } from 'zod';

export const loginSchema = z.object({
  email: z.email(),
  pin: z.string().regex(/^\d{4}$/),
});

export type LoginForm = z.infer<typeof loginSchema>;
