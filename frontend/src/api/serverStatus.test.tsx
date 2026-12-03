import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { act, render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";

import { ServerWakeBanner } from "@/components/ServerWakeBanner";
import { notifyGlobalError } from "@/lib/errors";
import { toast } from "@/lib/toast";
import { API, fail, ok } from "@/test/http";
import { createTestQueryClient } from "@/test/render";
import { server } from "@/test/server";

import { api } from "./client";
import { ApiError } from "./envelope";
import { POLL_EVERY_MS, serverStatus, SLOW_AFTER_MS } from "./serverStatus";

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

test("a slow request shows the notice until the server answers", () => {
  vi.useFakeTimers();
  const finish = serverStatus.track();

  vi.advanceTimersByTime(SLOW_AFTER_MS - 1);
  expect(serverStatus.isWaking()).toBe(false);
  vi.advanceTimersByTime(1);
  expect(serverStatus.isWaking()).toBe(true);

  finish("answered");
  expect(serverStatus.isWaking()).toBe(false);
});

test("a slow request is just slow when the server answered another one meanwhile", () => {
  vi.useFakeTimers();
  serverStatus.track();
  const quick = serverStatus.track();

  vi.advanceTimersByTime(500);
  quick("answered");
  vi.advanceTimersByTime(SLOW_AFTER_MS);

  expect(serverStatus.isWaking()).toBe(false);
});

test("a canceled request does not show the notice", () => {
  vi.useFakeTimers();
  serverStatus.track()("canceled");

  vi.advanceTimersByTime(SLOW_AFTER_MS * 2);

  expect(serverStatus.isWaking()).toBe(false);
});

test("no notice when the browser is offline", () => {
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);

  serverStatus.track()("unreachable");

  expect(serverStatus.isWaking()).toBe(false);
});

test.each([502, 503, 504])("a %i from the host means the server is waking up", async (status) => {
  server.use(http.get(`${API}/thing/`, () => new HttpResponse("Service starting", { status })));

  await api.get("/thing/").catch(() => undefined);

  expect(serverStatus.isWaking()).toBe(true);
});

test("a 503 from our own API does not", async () => {
  server.use(http.get(`${API}/thing/`, () => fail(503, "Wikidata is not available.")));

  await api.get("/thing/").catch(() => undefined);

  expect(serverStatus.isWaking()).toBe(false);
});

test("no answer at all means the server is waking up", async () => {
  server.use(http.get(`${API}/thing/`, () => HttpResponse.error()));

  await api.get("/thing/").catch(() => undefined);

  expect(serverStatus.isWaking()).toBe(true);
});

test("the health endpoint is asked until the server is up", async () => {
  let calls = 0;
  server.use(
    http.get(`${API}/health/`, () => {
      calls += 1;
      return calls === 1 ? new HttpResponse(null, { status: 502 }) : ok({ status: "ok" });
    }),
  );
  vi.useFakeTimers();

  serverStatus.track()("unreachable");
  await vi.advanceTimersByTimeAsync(POLL_EVERY_MS);
  await vi.waitFor(() => expect(calls).toBe(1));
  expect(serverStatus.isWaking()).toBe(true);

  await vi.advanceTimersByTimeAsync(POLL_EVERY_MS);
  await vi.waitFor(() => expect(serverStatus.isWaking()).toBe(false));
  expect(calls).toBe(2);
});

test("error toasts wait while the server is waking up", () => {
  serverStatus.track()("unreachable");

  notifyGlobalError(new ApiError(0, "offline"));
  notifyGlobalError(new ApiError(500, "down"));
  notifyGlobalError(new ApiError(429, "throttled"));

  expect(toast.getSnapshot().map((item) => item.message)).toEqual([
    "Too many requests. Please wait a moment and try again.",
  ]);
});

function Crafts() {
  const { data } = useQuery({ queryKey: ["crafts"], queryFn: () => api.get<string[]>("/crafts/") });
  return <p>{data ? data.join(", ") : "No crafts yet"}</p>;
}

test("the banner explains the wait and loads the page again when the server is up", async () => {
  let up = false;
  server.use(
    http.get(`${API}/crafts/`, () => (up ? ok(["Kilim"]) : HttpResponse.error())),
    http.get(`${API}/health/`, () => (up ? ok({ status: "ok" }) : HttpResponse.error())),
  );
  vi.useFakeTimers({ shouldAdvanceTime: true });
  render(
    <QueryClientProvider client={createTestQueryClient()}>
      <ServerWakeBanner />
      <Crafts />
    </QueryClientProvider>,
  );

  const banner = await screen.findByRole("status");
  expect(banner).toHaveTextContent("Waking up the server");
  expect(banner).toHaveTextContent("Render's free plan");
  expect(screen.getByText("No crafts yet")).toBeInTheDocument();

  up = true;
  await act(() => vi.advanceTimersByTimeAsync(POLL_EVERY_MS));

  expect(await screen.findByText("Kilim")).toBeInTheDocument();
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
});
