import { createBrowserRouter, type RouteObject } from "react-router";

import { ProtectedRoute } from "./components/protected-route";
import { AccountPage } from "./pages/account/account-page";
import { LoginPage } from "./pages/auth/login-page";
import { RegisterPage } from "./pages/auth/register-page";
import { StatusPage } from "./pages/status/status-page";

export const routes: RouteObject[] = [
  { path: "/", element: <StatusPage /> },
  { path: "/register", element: <RegisterPage /> },
  { path: "/login", element: <LoginPage /> },
  {
    element: <ProtectedRoute />,
    children: [{ path: "/account", element: <AccountPage /> }],
  },
];

export const router = createBrowserRouter(routes);
