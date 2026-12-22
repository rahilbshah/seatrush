import { Navigate, Outlet, useLocation } from "react-router";
import { useCurrentUser } from "../hooks/use-current-user";
import { FormError } from "./ui/form-error";

// TODO(human) 3: only logged-in users may see the page. Three cases:
//   still checking: "Loading…"
//   logged out:     go to /login, and remember where the user wanted to go
//   logged in:      the page (<Outlet />), as below
export function ProtectedRoute() {
  const location = useLocation();
  const { data: user, isPending, error } = useCurrentUser();

  if (isPending) return <p>Loading…</p>;

  if (error && !user) return <FormError error={error} />;

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return <Outlet />;
}
