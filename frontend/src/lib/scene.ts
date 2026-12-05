import type { ExcalidrawElement } from "@excalidraw/excalidraw/element/types";
import type { ExcalidrawInitialDataState } from "@excalidraw/excalidraw/types";

export const SCENE_URL = "/assets/roadmap.excalidraw";

export async function loadScene(): Promise<ExcalidrawInitialDataState> {
  const response = await fetch(SCENE_URL);
  if (!response.ok) throw new Error(`Could not load ${SCENE_URL} (${response.status})`);
  const scene = (await response.json()) as ExcalidrawInitialDataState;
  return { elements: scene.elements, appState: scene.appState, files: scene.files };
}

function findFrameByName(
  elements: readonly ExcalidrawElement[],
  name: string,
): ExcalidrawElement | undefined {
  const wanted = name.trim().toLowerCase();
  return elements.find(
    (element) =>
      (element.type === "frame" || element.type === "magicframe") &&
      (element.name ?? "").trim().toLowerCase() === wanted,
  );
}

/**
 * Fallback chain: tier frame ("pca-analogy") -> module frame ("pca") -> null.
 * null means "no tagged frame yet"; the caller then fits the whole scene.
 */
export function resolveCameraTarget(
  elements: readonly ExcalidrawElement[],
  targetFrame: string,
  moduleFrame: string,
): ExcalidrawElement | null {
  return findFrameByName(elements, targetFrame) ?? findFrameByName(elements, moduleFrame) ?? null;
}

/** Turns an element link like "/module/pca" into an in-app path, or null if external. */
export function toInternalPath(link: string | null): string | null {
  if (!link) return null;
  if (link.startsWith("/module/")) return link;
  try {
    const url = new URL(link);
    if (typeof window !== "undefined" && url.origin === window.location.origin) {
      return url.pathname;
    }
  } catch {
    return null;
  }
  return null;
}
