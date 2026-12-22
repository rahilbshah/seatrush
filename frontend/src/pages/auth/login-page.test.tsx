import { cleanup, fireEvent, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { apiError, fakeApi, json, RAHIL } from "../../testing/fake-api";
import { renderApp } from "../../testing/render";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function fillAndSubmit() {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: RAHIL.email } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "long-enough" } });
  fireEvent.click(screen.getByRole("button", { name: "Log in" }));
}

/** An API that remembers whether you're logged in, like the real one. */
function apiWithSession() {
  let loggedIn = false;
  return fakeApi({
    "GET /auth/me": () =>
      loggedIn ? json(200, RAHIL) : apiError(401, "NOT_AUTHENTICATED", "Not logged in."),
    "POST /auth/login": () => {
      loggedIn = true;
      return json(200, RAHIL);
    },
  });
}

test("logs in and shows the account page", async () => {
  const calls = apiWithSession();
  const router = renderApp("/login");
  fillAndSubmit();

  expect(await screen.findByText("Hi, rahil")).toBeTruthy();
  expect(router.state.location.pathname).toBe("/account");
  expect(calls.find((call) => call.request === "POST /auth/login")?.body).toEqual({
    email: RAHIL.email,
    password: "long-enough",
  });
});

test("a wrong password shows the API's message and stays on the page", async () => {
  fakeApi({
    "GET /auth/me": () => apiError(401, "NOT_AUTHENTICATED", "Not logged in."),
    "POST /auth/login": () => apiError(401, "INVALID_CREDENTIALS", "Invalid email or password."),
  });
  const router = renderApp("/login");
  fillAndSubmit();

  expect((await screen.findByRole("alert")).textContent).toBe("Invalid email or password.");
  expect(router.state.location.pathname).toBe("/login");
});

test("goes back to the page the user wanted, with its query", async () => {
  apiWithSession();
  const router = renderApp("/account?tab=tickets");
  await screen.findByRole("heading", { name: "Log in" });
  fillAndSubmit();

  expect(await screen.findByText("Hi, rahil")).toBeTruthy();
  expect(router.state.location.search).toBe("?tab=tickets");
});
