"use client";

import dynamic from "next/dynamic";

// Excalidraw touches `window` at import time, so it must never run on the server.
// `ssr: false` is only allowed inside a Client Component (see Next.js lazy-loading docs).
export const Canvas = dynamic(() => import("./ExcalidrawCanvas"), {
  ssr: false,
  loading: () => <div className="canvas-placeholder">Loading canvas…</div>,
});
