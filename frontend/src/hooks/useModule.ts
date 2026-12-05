"use client";

import { useCallback, useEffect, useState } from "react";

import { fetchModule } from "@/lib/api";
import type { ModuleId, ModulePayload } from "@/lib/types";

// Render's free tier sleeps when idle; the first request can take 30-60s.
const SLOW_AFTER_MS = 3000;

type ModuleState =
  | { status: "loading"; isSlow: boolean }
  | { status: "error"; message: string }
  | { status: "success"; data: ModulePayload };

type Settled = { requestKey: string } & (
  | { ok: true; data: ModulePayload }
  | { ok: false; message: string }
);

/**
 * Fetch a module, with a "server is waking up" hint and manual retry.
 *
 * "Loading" is derived, not stored: if the last settled result belongs to an
 * older request key, we are loading. This avoids resetting state synchronously
 * inside the effect (which React's lint rules flag as a cascading render).
 */
export function useModule(moduleId: ModuleId): ModuleState & { retry: () => void } {
  const [attempt, setAttempt] = useState(0);
  const [settled, setSettled] = useState<Settled | null>(null);
  const [slowKey, setSlowKey] = useState<string | null>(null);
  const requestKey = `${moduleId}#${attempt}`;

  useEffect(() => {
    const controller = new AbortController();
    const slowTimer = setTimeout(() => setSlowKey(requestKey), SLOW_AFTER_MS);

    fetchModule(moduleId, controller.signal)
      .then((data) => setSettled({ requestKey, ok: true, data }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message = error instanceof Error ? error.message : "Unknown error.";
        setSettled({ requestKey, ok: false, message });
      })
      .finally(() => clearTimeout(slowTimer));

    // Cleanup: cancel the request if the user navigates away or retries.
    return () => {
      controller.abort();
      clearTimeout(slowTimer);
    };
  }, [moduleId, requestKey]);

  const retry = useCallback(() => setAttempt((count) => count + 1), []);

  if (settled?.requestKey !== requestKey) {
    return { status: "loading", isSlow: slowKey === requestKey, retry };
  }
  return settled.ok
    ? { status: "success", data: settled.data, retry }
    : { status: "error", message: settled.message, retry };
}
