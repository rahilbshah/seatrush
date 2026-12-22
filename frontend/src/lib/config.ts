// Where the API lives, as the browser sees it. Locally, Vite passes /api on to the backend.
export const API_URL: string = import.meta.env.VITE_API_URL ?? "/api";

// Every network call has a timeout (global.md).
export const API_TIMEOUT_MS = 10_000;
