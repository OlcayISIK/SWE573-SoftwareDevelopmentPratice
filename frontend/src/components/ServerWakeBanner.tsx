import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import { useServerStatus } from "@/api/serverStatus";

/** Shown while the API is waking up on its free host; loads again what failed meanwhile. */
export function ServerWakeBanner() {
  const { waking, since } = useServerStatus();
  const queryClient = useQueryClient();
  const wasWaking = useRef(false);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (waking) {
      wasWaking.current = true;
      return;
    }
    if (wasWaking.current) {
      wasWaking.current = false;
      void queryClient.refetchQueries({ predicate: (query) => query.state.status === "error" });
    }
  }, [waking, queryClient]);

  useEffect(() => {
    if (!waking) {
      return;
    }
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [waking]);

  if (!waking) {
    return null;
  }

  const seconds = since ? Math.max(0, Math.round((now - since) / 1000)) : 0;

  return (
    <div
      role="status"
      className="animate-slide-up fixed bottom-4 left-1/2 z-[1600] flex w-[min(34rem,calc(100vw-2rem))] -translate-x-1/2 items-start gap-4 rounded-2xl bg-deep-sea px-5 py-4 text-white shadow-xl"
    >
      <span
        aria-hidden="true"
        className="mt-1 h-6 w-6 shrink-0 animate-spin rounded-full border-[3px] border-white/20 border-t-amber"
      />
      <div className="flex-1 text-sm">
        <p className="font-display text-base font-semibold">Waking up the server…</p>
        <p className="mt-1 text-stone-200">
          This project runs on Render&apos;s free plan, which puts the server to sleep when no one
          has used it for a while. Starting it again takes about a minute. Please wait: the page
          will load by itself.
        </p>
        <p aria-hidden="true" className="mt-2 text-xs text-stone-300">
          Waiting {seconds} s
        </p>
      </div>
    </div>
  );
}
