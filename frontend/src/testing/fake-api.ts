import { vi } from "vitest";

export const RAHIL = {
  id: "5d17b7f0-0000-4000-8000-000000000001",
  username: "rahil",
  email: "rahil@example.com",
  created_at: "2026-12-22T10:00:00Z",
};

export const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status });

export const apiError = (status: number, code: string, message: string) =>
  json(status, { error: { code, message, request_id: "test" } });

/** Answers per "METHOD /path". A request that isn't listed fails the test's expectations loudly. */
export function fakeApi(answers: Record<string, () => Response>) {
  const calls: { request: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const request = `${init.method ?? "GET"} ${url.replace(/^\/api/, "")}`;
    calls.push({ request, body: init.body ? JSON.parse(String(init.body)) : undefined });
    const answer = answers[request];
    if (!answer) {
      throw new Error(`fakeApi has no answer for ${request}`);
    }
    return answer();
  });
  return calls;
}
