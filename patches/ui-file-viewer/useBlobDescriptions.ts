"use client";

/**
 * Local addition (cognee-memory): read the head of each hashed text blob in a
 * dataset so its row can be titled, like the reader on the dataset detail
 * page (bounded concurrency, prefix-only reads).
 *
 * Each blob is requested at most once per dataset. The effect re-runs whenever
 * a result lands or a page of rows loads, so without the `requested` set every
 * re-run would start another pass over the blobs still in flight — and the
 * earlier passes keep fetching, since cancelling a run only drops its results.
 * That multiplies requests quadratically and can hang the page.
 *
 * Results are kept in localStorage by data id: a stored blob's content never
 * changes under the same id, so a title read once is shown straight away on the
 * next visit instead of flashing the hashed name first. Failed reads (null) are
 * not stored, so they are retried next time.
 */
import { useEffect, useMemo, useRef, useState } from "react";
import describeTextBlob, { blobsToRead, type NamedRow, type TextBlobDescription } from "./describeTextBlob";
import forEachWithConcurrency from "@/utils/forEachWithConcurrency";
import readTextPrefix from "@/utils/readTextPrefix";
import type { CogneeInstance } from "@/modules/instances/types";

const CONCURRENCY = 6;
const PREFIX_BYTES = 8 * 1024;
// Bump the version when the title rules change, so old titles are re-read.
const CACHE_KEY = "cognee-memory:blob-titles:v1";
const CACHE_MAX = 5000;
const CACHE_WRITE_DELAY_MS = 500;
// Stable empty map so the effects below do not re-run on every render.
const EMPTY: Record<string, TextBlobDescription | null> = {};

let cache: Record<string, TextBlobDescription> | null = null;
let writeTimer: ReturnType<typeof setTimeout> | null = null;

function loadCache(): Record<string, TextBlobDescription> {
  if (cache) return cache;
  if (typeof window === "undefined") return {};
  try {
    const parsed: unknown = JSON.parse(window.localStorage.getItem(CACHE_KEY) ?? "{}");
    cache = parsed && typeof parsed === "object" ? (parsed as Record<string, TextBlobDescription>) : {};
  } catch {
    cache = {};
  }
  return cache;
}

function remember(id: string, description: TextBlobDescription): void {
  const c = loadCache();
  if (typeof window === "undefined") return;
  delete c[id]; // re-insert so the newest entries survive trimming
  c[id] = description;
  const keys = Object.keys(c);
  for (const key of keys.slice(0, Math.max(0, keys.length - CACHE_MAX))) delete c[key];
  if (writeTimer) return;
  writeTimer = setTimeout(() => {
    writeTimer = null;
    try {
      window.localStorage.setItem(CACHE_KEY, JSON.stringify(c));
    } catch {
      // Storage full or blocked: titles still work, they just are not kept.
    }
  }, CACHE_WRITE_DELAY_MS);
}

export default function useBlobDescriptions(
  instance: CogneeInstance | null | undefined,
  datasetId: string | null,
  rows: NamedRow[],
): Record<string, TextBlobDescription | null> {
  const [state, setState] = useState<{ datasetId: string | null; map: Record<string, TextBlobDescription | null> }>(
    { datasetId, map: {} },
  );
  const read = state.datasetId === datasetId ? state.map : EMPTY;
  // Titles remembered from earlier visits, for the rows on screen.
  const remembered = useMemo(() => {
    const c = loadCache();
    const out: Record<string, TextBlobDescription> = {};
    for (const row of rows) if (c[row.id]) out[row.id] = c[row.id];
    return out;
  }, [rows]);
  const map = useMemo(() => ({ ...remembered, ...read }), [remembered, read]);
  // Blob ids already handed to a reader, for the dataset currently shown.
  const requested = useRef<{ datasetId: string | null; ids: Set<string> }>({ datasetId, ids: new Set() });

  useEffect(() => {
    if (!instance || !datasetId) return;
    if (requested.current.datasetId !== datasetId) requested.current = { datasetId, ids: new Set() };
    const ids = requested.current.ids;
    const targets = blobsToRead(rows, map).filter((row) => !ids.has(row.id));
    if (targets.length === 0) return;
    for (const row of targets) ids.add(row.id);

    const forDataset = datasetId;
    const stillShown = () => requested.current.datasetId === forDataset;
    void forEachWithConcurrency(
      targets,
      CONCURRENCY,
      async (row) => {
        if (!stillShown()) return null; // the user moved to another dataset: skip the read
        try {
          const res = await instance.fetch(`/v1/datasets/${forDataset}/data/${row.id}/raw`);
          if (!res.ok) return null;
          return describeTextBlob(await readTextPrefix(res, PREFIX_BYTES));
        } catch {
          return null;
        }
      },
      (row, description) => {
        if (description) remember(row.id, description);
        if (!stillShown()) return;
        setState((prev) => {
          const base = prev.datasetId === forDataset ? prev.map : {};
          return row.id in base ? prev : { datasetId: forDataset, map: { ...base, [row.id]: description } };
        });
      },
    );
  }, [instance, datasetId, rows, map]);

  return map;
}
