/**
 * Tiny in-process TTL cache for no-argument async loaders.
 *
 * The dashboard is public and its data only changes once a day, so we avoid running
 * several Supabase queries on every page view. Concurrent requests share one in-flight
 * load, and if a refresh fails the last good value is served instead of an error page.
 */
export function ttlCache<R>(load: () => Promise<R>, ttlMs: number): () => Promise<R> {
  let value: { at: number; data: R } | null = null;
  let inflight: Promise<R> | null = null;

  return async () => {
    if (value && Date.now() - value.at < ttlMs) return value.data;
    if (inflight) return inflight;

    inflight = load()
      .then((data) => {
        value = { at: Date.now(), data };
        return data;
      })
      .catch((err) => {
        if (value) return value.data; // serve stale rather than fail
        throw err;
      })
      .finally(() => {
        inflight = null;
      });
    return inflight;
  };
}

export const CACHE_MS = Math.max(0, Number(process.env.CACHE_SECONDS ?? 300)) * 1000;
