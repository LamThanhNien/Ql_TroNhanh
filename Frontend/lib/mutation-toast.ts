import { toast } from "sonner";
import type { AxiosError } from "axios";

interface ToastMessages {
  success: string;
  /** Override error message. If omitted, uses backend `detail` or generic fallback. */
  error?: string;
}

function extractError(err: unknown, fallback: string): string {
  const ax = err as AxiosError<{ detail?: string; message?: string }>;
  return (
    ax?.response?.data?.detail ||
    ax?.response?.data?.message ||
    (err instanceof Error ? err.message : null) ||
    fallback
  );
}

/**
 * Wrap an async mutation with toast feedback.
 * Returns the result on success, or `null` on error (also fires toast.error).
 */
export async function withToast<T>(
  fn: () => Promise<T>,
  msgs: ToastMessages,
): Promise<T | null> {
  try {
    const result = await fn();
    toast.success(msgs.success);
    return result;
  } catch (err) {
    const message = msgs.error ?? extractError(err, "Đã có lỗi xảy ra");
    toast.error(message);
    return null;
  }
}
