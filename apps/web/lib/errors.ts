export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string, message: string, readonly details: Record<string, unknown> = {}) {
    super(message);
  }
}
export const errorText = (error: unknown) => error instanceof Error ? error.message : "Something went wrong. Try again.";
