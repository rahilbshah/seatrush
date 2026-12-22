import { ApiError } from "../../services/api-client";

/** The API's own message if there is one. role="alert" makes screen readers read it out. */
export function FormError({ error }: { error: Error | null }) {
  if (!error) {
    return null;
  }
  const message =
    error instanceof ApiError ? error.message : "Can't reach the server. Please try again.";
  return (
    <p role="alert" className="text-sm text-red-700">
      {message}
    </p>
  );
}
