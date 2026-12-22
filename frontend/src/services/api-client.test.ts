import { afterEach, expect, test, vi } from "vitest";

import { apiGet } from "./api-client";

afterEach(() => vi.unstubAllGlobals());

const answer = (status: number, body: string) =>
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(body, { status })));

test("turns our error shape into an ApiError", async () => {
  const error = { code: "EVENT_NOT_FOUND", message: "No such event.", request_id: "abc" };
  answer(404, JSON.stringify({ error }));

  await expect(apiGet("/events/1")).rejects.toMatchObject({
    status: 404,
    code: "EVENT_NOT_FOUND",
    message: "No such event.",
    requestId: "abc",
  });
});

test("an error without our shape still becomes an ApiError", async () => {
  answer(502, "<html>Bad gateway</html>");

  await expect(apiGet("/healthz")).rejects.toMatchObject({ status: 502, code: "UNKNOWN" });
});
