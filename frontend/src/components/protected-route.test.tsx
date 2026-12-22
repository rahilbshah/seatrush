import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { apiError, fakeApi, json, RAHIL } from "../testing/fake-api";
import { renderApp } from "../testing/render";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("a logged-in user sees the page", async () => {
  fakeApi({ "GET /auth/me": () => json(200, RAHIL) });
  const router = renderApp("/account");

  expect(await screen.findByText("Hi, rahil")).toBeTruthy();
  expect(router.state.location.pathname).toBe("/account");
});

test("shows Loading while it checks, and doesn't jump to the login page", () => {
  vi.stubGlobal("fetch", () => new Promise(() => undefined));
  const router = renderApp("/account");

  expect(screen.getByText("Loading…")).toBeTruthy();
  expect(router.state.location.pathname).toBe("/account");
});

test("a logged-out visitor goes to the login page", async () => {
  fakeApi({ "GET /auth/me": () => apiError(401, "NOT_AUTHENTICATED", "Not logged in.") });
  const router = renderApp("/account");

  await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
});

test("logging out leaves the protected page", async () => {
  fakeApi({
    "GET /auth/me": () => json(200, RAHIL),
    "POST /auth/logout": () => new Response(null, { status: 204 }),
  });
  const router = renderApp("/account");
  fireEvent.click(await screen.findByRole("button", { name: "Log out" }));

  await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
});

test("a backend that is down doesn't look like being logged out", async () => {
  fakeApi({ "GET /auth/me": () => new Response("", { status: 502 }) });
  const router = renderApp("/account");

  expect(await screen.findByText("Something went wrong. Please try again.")).toBeTruthy();
  expect(router.state.location.pathname).toBe("/account");
});
