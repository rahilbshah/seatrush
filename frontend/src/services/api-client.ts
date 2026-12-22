import { API_TIMEOUT_MS, API_URL } from "../lib/config";

/** An answer from the API that isn't a success. `code` is stable, `message` is for people. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | undefined;

  constructor(status: number, code: string, message: string, requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

interface ErrorBody {
  error?: { code?: string; message?: string; request_id?: string };
}

async function toApiError(response: Response): Promise<ApiError> {
  // Not every error comes from our API: a proxy can answer with HTML or nothing at all.
  const body = (await response.json().catch(() => null)) as ErrorBody | null;
  return new ApiError(
    response.status,
    body?.error?.code ?? "UNKNOWN",
    body?.error?.message ?? "Something went wrong. Please try again.",
    body?.error?.request_id,
  );
}

/** GET a JSON answer. Throws ApiError on a non-2xx status. `signal` cancels the request. */
export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const timeout = AbortSignal.timeout(API_TIMEOUT_MS);
  const response = await fetch(`${API_URL}${path}`, {
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });
  if (!response.ok) {
    throw await toApiError(response);
  }
  return (await response.json()) as T;
}
