"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Observer pattern: report which section currently crosses the middle of the viewport.
 *
 * We shrink the observer's "root" to a thin band in the middle of the screen
 * (rootMargin -45% top and bottom) instead of using threshold 0.5. A section
 * taller than the screen can never be 50% visible, but it always crosses the middle.
 */
export function useActiveTier<Key extends string>(keys: readonly Key[]) {
  const [activeKey, setActiveKey] = useState<Key>(keys[0]);
  const elementsRef = useRef(new Map<Key, HTMLElement>());

  useEffect(() => {
    const keyByElement = new Map<Element, Key>();
    elementsRef.current.forEach((element, key) => keyByElement.set(element, key));

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          const key = keyByElement.get(entry.target);
          if (entry.isIntersecting && key) setActiveKey(key);
        }
      },
      { rootMargin: "-45% 0px -45% 0px" },
    );
    keyByElement.forEach((_, element) => observer.observe(element));
    return () => observer.disconnect();
  }, [keys]);

  /** Callback ref factory: `<section ref={register("analogy")}>` */
  const register = (key: Key) => (element: HTMLElement | null) => {
    if (element) elementsRef.current.set(key, element);
    else elementsRef.current.delete(key);
  };

  return { activeKey, register };
}
