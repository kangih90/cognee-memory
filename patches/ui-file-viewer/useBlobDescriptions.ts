"use client";

/**
 * Local addition (cognee-memory): read the head of each hashed text blob in a
 * dataset so its row can be titled. Mirrors the reader on the dataset detail
 * page (bounded concurrency, prefix-only reads).
 */
import { useEffect, useState } from "react";
import describeTextBlob, { blobsToRead, type NamedRow, type TextBlobDescription } from "./describeTextBlob";
import forEachWithConcurrency from "@/utils/forEachWithConcurrency";
import readTextPrefix from "@/utils/readTextPrefix";
import type { CogneeInstance } from "@/modules/instances/types";

const CONCURRENCY = 6;
const PREFIX_BYTES = 8 * 1024;
// Stable empty map so the effect below does not re-run on every render.
const EMPTY: Record<string, TextBlobDescription | null> = {};

export default function useBlobDescriptions(
  instance: CogneeInstance | null | undefined,
  datasetId: string | null,
  rows: NamedRow[],
): Record<string, TextBlobDescription | null> {
  const [state, setState] = useState<{ datasetId: string | null; map: Record<string, TextBlobDescription | null> }>(
    { datasetId, map: {} },
  );
  const map = state.datasetId === datasetId ? state.map : EMPTY;

  useEffect(() => {
    if (!instance || !datasetId) return;
    const targets = blobsToRead(rows, map);
    if (targets.length === 0) return;
    let cancelled = false;
    void forEachWithConcurrency(
      targets,
      CONCURRENCY,
      async (row) => {
        try {
          const res = await instance.fetch(`/v1/datasets/${datasetId}/data/${row.id}/raw`);
          if (!res.ok) return null;
          return describeTextBlob(await readTextPrefix(res, PREFIX_BYTES));
        } catch {
          return null;
        }
      },
      (row, description) => {
        if (cancelled) return;
        setState((prev) => {
          const base = prev.datasetId === datasetId ? prev.map : {};
          return row.id in base ? prev : { datasetId, map: { ...base, [row.id]: description } };
        });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [instance, datasetId, rows, map]);

  return map;
}
