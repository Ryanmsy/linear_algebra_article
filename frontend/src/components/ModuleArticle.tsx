"use client";

import type { ExcalidrawImperativeAPI } from "@excalidraw/excalidraw/types";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Canvas } from "@/components/Canvas";
import { MarkdownMath } from "@/components/MarkdownMath";
import { useActiveTier } from "@/hooks/useActiveTier";
import { useModule } from "@/hooks/useModule";
import { loadScene, resolveCameraTarget } from "@/lib/scene";
import {
  MODULE_IDS,
  TIER_KEYS,
  TIER_LABELS,
  type ModuleId,
  type ModulePayload,
} from "@/lib/types";

import styles from "./ModuleArticle.module.css";

const CAMERA_ANIMATION_MS = 700;

export function ModuleArticle({ moduleId }: { moduleId: ModuleId }) {
  const moduleState = useModule(moduleId);

  if (moduleState.status === "loading") {
    return (
      <main className={styles.status}>
        <p>Loading…</p>
        {moduleState.isSlow && <p className={styles.hint}>The server is waking up. This can take up to a minute.</p>}
      </main>
    );
  }
  if (moduleState.status === "error") {
    return (
      <main className={styles.status}>
        <p>Couldn&apos;t load this module. {moduleState.message}</p>
        <button type="button" onClick={moduleState.retry}>
          Try again
        </button>
        <Link href="/">← Back to the roadmap</Link>
      </main>
    );
  }
  // Mount the article only once data exists, so the scroll observer sees real sections.
  return <ArticleView payload={moduleState.data} />;
}

function ArticleView({ payload }: { payload: ModulePayload }) {
  const [api, setApi] = useState<ExcalidrawImperativeAPI | null>(null);
  const { activeKey, register } = useActiveTier(TIER_KEYS);

  // Sync the camera with whichever tier is in the middle of the screen.
  useEffect(() => {
    if (!api) return;
    const tier = payload[activeKey];
    const target = resolveCameraTarget(api.getSceneElements(), tier.target_frame, payload.id);
    api.scrollToContent(target ?? undefined, {
      fitToContent: true,
      animate: true,
      duration: CAMERA_ANIMATION_MS,
    });
  }, [api, activeKey, payload]);

  const index = MODULE_IDS.indexOf(payload.id);
  const previousId = MODULE_IDS[index - 1];
  const nextId = MODULE_IDS[index + 1];

  return (
    <main className={styles.layout}>
      <article className={styles.text}>
        <Link href="/" className={styles.back}>
          ← Roadmap
        </Link>
        <h1>{payload.title}</h1>
        {TIER_KEYS.map((key) => (
          <section
            key={key}
            ref={register(key)}
            className={`${styles.tier} ${key === activeKey ? styles.active : ""}`}
          >
            <h2 className={styles.tierLabel}>{TIER_LABELS[key]}</h2>
            <MarkdownMath text={payload[key].text} />
          </section>
        ))}
        <nav className={styles.pager}>
          {previousId ? <Link href={`/module/${previousId}`}>← Previous</Link> : <span />}
          {nextId ? <Link href={`/module/${nextId}`}>Next →</Link> : <Link href="/">Finish ✓</Link>}
        </nav>
      </article>
      <aside className={styles.canvas}>
        <Canvas initialData={loadScene} excalidrawAPI={setApi} />
      </aside>
    </main>
  );
}
