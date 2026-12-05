"use client";

import type { ExcalidrawCanvasProps } from "@/components/ExcalidrawCanvas";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Canvas } from "@/components/Canvas";
import { loadScene, toInternalPath } from "@/lib/scene";
import { MODULE_IDS } from "@/lib/types";

import styles from "./RoadmapCanvas.module.css";

export function RoadmapCanvas() {
  const router = useRouter();

  // Flowchart nodes carry an Excalidraw link like "/module/pca".
  // Intercept it and use client-side navigation instead of a full page load.
  const handleLinkOpen: ExcalidrawCanvasProps["onLinkOpen"] = (element, event) => {
    const path = toInternalPath(element.link);
    if (!path) return;
    event.preventDefault();
    router.push(path);
  };

  return (
    <main className={styles.page}>
      <Canvas initialData={loadScene} onLinkOpen={handleLinkOpen} />
      {/* TEMPORARY: until flowchart nodes are tagged with links in Excalidraw. */}
      <nav className={styles.moduleList} aria-label="Modules">
        <strong>Modules</strong>
        {MODULE_IDS.map((id) => (
          <Link key={id} href={`/module/${id}`}>
            {id}
          </Link>
        ))}
      </nav>
    </main>
  );
}
