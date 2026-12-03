import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";

import { serverStatus } from "@/api/serverStatus";
import { session } from "@/api/session";
import { toast } from "@/lib/toast";

import { server } from "./server";

vi.mock("@/features/crafts/components/map/MapView", () => import("./mocks/MapView"));
vi.mock("@/features/crafts/components/map/LocationMap", () => import("./mocks/LocationMap"));

// jsdom does not implement scrolling; Leaflet calls it when focusing markers.
window.scrollTo = () => undefined;

// jsdom has no layout, so nothing ever resizes; the map only needs the constructor to exist.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// React Router builds requests with jsdom's AbortSignal, which Node's Request rejects.
// Navigation aborts do not matter in tests, so the signal is dropped.
const NodeRequest = globalThis.Request;
globalThis.Request = class extends NodeRequest {
  constructor(input: RequestInfo | URL, init?: RequestInit) {
    const { signal: _signal, ...rest } = init ?? {};
    super(input, rest);
  }
} as typeof Request;

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => {
  cleanup();
  server.resetHandlers();
  session.clear();
  serverStatus.reset();
  toast.clear();
  localStorage.clear();
});
afterAll(() => server.close());
