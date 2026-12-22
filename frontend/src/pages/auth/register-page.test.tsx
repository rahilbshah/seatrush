import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { apiError, fakeApi, json, RAHIL } from "../../testing/fake-api";
import { renderApp } from "../../testing/render";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function fillAndSubmit() {
  fireEvent.change(screen.getByLabelText("Username"), { target: { value: "rahil" } });
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: RAHIL.email } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "long-enough" } });
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
}

test("sends the form and goes to the login page", async () => {
  const calls = fakeApi({ "POST /auth/register": () => json(201, RAHIL) });
  const router = renderApp("/register");
  fillAndSubmit();

  await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
  expect(calls[0]?.body).toEqual({
    username: "rahil",
    email: RAHIL.email,
    password: "long-enough",
  });
});

test("shows the API's message and stays on the page", async () => {
  fakeApi({ "POST /auth/register": () => apiError(409, "EMAIL_TAKEN", "Email is already taken.") });
  const router = renderApp("/register");
  fillAndSubmit();

  expect((await screen.findByRole("alert")).textContent).toBe("Email is already taken.");
  expect(router.state.location.pathname).toBe("/register");
});
