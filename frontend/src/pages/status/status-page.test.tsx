import { cleanup, fireEvent, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { renderWithQuery } from "../../testing/render";
import { StatusPage } from "./status-page";

const up = () => Promise.resolve(new Response('{"status":"ok"}', { status: 200 }));
const down = () => Promise.resolve(new Response("", { status: 500 }));

function stubFetch(answer: () => Promise<Response>) {
  const fetchMock = vi.fn(answer);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("shows that it is checking while the request runs", () => {
  stubFetch(() => new Promise(() => undefined));
  renderWithQuery(<StatusPage />);
  expect(screen.getByText("Checking the API…")).toBeTruthy();
});

test("shows that the API is up", async () => {
  const fetchMock = stubFetch(up);
  renderWithQuery(<StatusPage />);
  expect(await screen.findByText("The API is up.")).toBeTruthy();
  expect(fetchMock).toHaveBeenCalledWith("/api/healthz", expect.anything());
});

test("shows an error, and Try again asks the API again", async () => {
  const fetchMock = stubFetch(down);
  renderWithQuery(<StatusPage />);
  expect(await screen.findByText("The API is not reachable.")).toBeTruthy();

  fetchMock.mockImplementation(up);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("The API is up.")).toBeTruthy();
});
