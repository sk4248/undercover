import { useEffect, useState } from "react";

/** How often the screens ask the backend what has changed. */
export const POLL_MS = 2000;

/**
 * Load from the API, and load again every `every` milliseconds if given.
 * `load` must keep the same identity between renders.
 */
export function useApi<T>(load: () => Promise<T>, every?: number) {
  const [data, setData] = useState<T>();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let stopped = false;
    let timer: number | undefined;

    async function refresh() {
      try {
        const next = await load();
        if (stopped) return;
        setData(next);
        setFailed(false);
      } catch {
        if (stopped) return;
        setFailed(true);
      }
      if (every) timer = window.setTimeout(() => void refresh(), every);
    }

    void refresh();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [load, every]);

  return { data, failed };
}
