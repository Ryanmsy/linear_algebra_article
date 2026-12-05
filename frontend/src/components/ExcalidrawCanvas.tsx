"use client";

import { Excalidraw } from "@excalidraw/excalidraw";
import "@excalidraw/excalidraw/index.css";
import type { ExcalidrawProps } from "@excalidraw/excalidraw/types";

export type ExcalidrawCanvasProps = Pick<
  ExcalidrawProps,
  "initialData" | "excalidrawAPI" | "onLinkOpen"
>;

/** Read-only canvas: users can pan and zoom but not edit. */
export default function ExcalidrawCanvas(props: ExcalidrawCanvasProps) {
  return (
    <Excalidraw
      {...props}
      viewModeEnabled
      zenModeEnabled
      UIOptions={{ canvasActions: { export: false, loadScene: false, saveToActiveFile: false } }}
    />
  );
}
