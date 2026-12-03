import axios from "axios";
import { useSyncExternalStore } from "react";

import { config } from "@/lib/config";

/**
 * Tells when the API is waking up. The backend runs on Render's free plan, which stops it after
 * a quiet period; the next request waits about a minute while it starts, or fails with a 502,
 * 503, or no answer at all. While that lasts the app shows a notice instead of error messages,
 * and asks the health endpoint every few seconds until the server answers.
 */

/** A request still waiting after this long, with no answer from the server meanwhile. */
export const SLOW_AFTER_MS = 4000;
/** How often the health endpoint is asked while the server is waking up. */
export const POLL_EVERY_MS = 5000;

export type RequestOutcome = "answered" | "unreachable" | "canceled";

export interface ServerStatus {
  waking: boolean;
  /** When the notice appeared, in milliseconds since the epoch. */
  since: number | null;
}

const healthClient = axios.create({ baseURL: config.apiBaseUrl });

let status: ServerStatus = { waking: false, since: null };
let lastAnswerAt = 0;
let pollTimer: ReturnType<typeof setTimeout> | null = null;
let checking = false;
const slowTimers = new Set<ReturnType<typeof setTimeout>>();
const listeners = new Set<() => void>();

function setStatus(next: ServerStatus) {
  status = next;
  listeners.forEach((listener) => listener());
}

function stopPolling() {
  if (pollTimer) {
    clearTimeout(pollTimer);
    pollTimer = null;
  }
}

function startPolling() {
  if (pollTimer || checking) {
    return;
  }
  pollTimer = setTimeout(async () => {
    pollTimer = null;
    checking = true;
    try {
      await healthClient.get("/health/");
      checking = false;
      markAnswered();
    } catch {
      checking = false;
      if (status.waking) {
        startPolling();
      }
    }
  }, POLL_EVERY_MS);
}

function markWaking() {
  if (!status.waking) {
    setStatus({ waking: true, since: Date.now() });
  }
  startPolling();
}

function markAnswered() {
  lastAnswerAt = Date.now();
  stopPolling();
  if (status.waking) {
    setStatus({ waking: false, since: null });
  }
}

export const serverStatus = {
  /** Call when a request starts; call the returned function with how it ended. */
  track() {
    const startedAt = Date.now();
    const timer = setTimeout(() => {
      slowTimers.delete(timer);
      if (lastAnswerAt < startedAt) {
        markWaking();
      }
    }, SLOW_AFTER_MS);
    slowTimers.add(timer);

    return (outcome: RequestOutcome) => {
      clearTimeout(timer);
      slowTimers.delete(timer);
      if (outcome === "answered") {
        markAnswered();
      } else if (outcome === "unreachable" && navigator.onLine !== false) {
        markWaking();
      }
    };
  },
  isWaking: () => status.waking,
  getSnapshot: () => status,
  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  },
  /** For tests: forget everything and stop the timers. */
  reset() {
    stopPolling();
    slowTimers.forEach(clearTimeout);
    slowTimers.clear();
    checking = false;
    lastAnswerAt = 0;
    status = { waking: false, since: null };
  },
};

/** A 502, 503, or 504 is what the host answers while the server is starting. */
export function isWakingStatus(httpStatus: number | undefined) {
  return httpStatus === 502 || httpStatus === 503 || httpStatus === 504;
}

export function useServerStatus() {
  return useSyncExternalStore(serverStatus.subscribe, serverStatus.getSnapshot);
}
