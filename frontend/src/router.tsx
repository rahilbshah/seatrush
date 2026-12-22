import { createBrowserRouter } from "react-router";

import { StatusPage } from "./pages/status/status-page";

export const router = createBrowserRouter([{ path: "/", element: <StatusPage /> }]);
