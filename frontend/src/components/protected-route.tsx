import { Navigate, Outlet, useLocation } from "react-router";
import { useCurrentUser } from "../hooks/use-current-user";
import { FormError } from "./ui/form-error";

/** Only logged-in users see the page. Others go to /login, which sends them back afterwards. */
export function ProtectedRoute() {
  const location = useLocation();
  const { data: user, isPending, error } = useCurrentUser();

  if (isPending) return <p>Loading…</p>;

  // With a user in the cache, one failed background request shouldn't take the page away.
  if (error && !user) return <FormError error={error} />;

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return <Outlet />;
}
