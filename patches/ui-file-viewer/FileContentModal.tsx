"use client";

import { useEffect, useState, type ReactElement } from "react";
import { Loader } from "@mantine/core";
import ModalShell from "@/ui/elements/ModalShell";
import readTextPrefix from "@/utils/readTextPrefix";
import type { CogneeInstance } from "@/modules/instances/types";

// Local addition (cognee-memory): shows the raw text of one dataset file,
// read from /v1/datasets/{id}/data/{dataId}/raw. Large files are cut at MAX_BYTES.
const MAX_BYTES = 1024 * 1024;

type State =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "binary" }
  | { kind: "text"; text: string; truncated: boolean };

const smallButton = {
  background: "rgba(255,255,255,0.06)",
  border: "1px solid rgba(255,255,255,0.1)",
  borderRadius: 8,
  padding: "6px 12px",
  fontSize: 12,
  color: "rgba(237,236,234,0.7)",
  fontFamily: "inherit",
} as const;

export default function FileContentModal({
  instance,
  datasetId,
  file,
  onClose,
}: {
  instance: CogneeInstance;
  datasetId: string;
  file: { id: string; name: string; size?: number };
  onClose: () => void;
}): ReactElement {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await instance.fetch(`/v1/datasets/${datasetId}/data/${file.id}/raw`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const text = await readTextPrefix(res, MAX_BYTES);
        if (cancelled) return;
        if (text.slice(0, 8192).includes("\u0000")) {
          setState({ kind: "binary" });
          return;
        }
        const truncated = (file.size ?? 0) > MAX_BYTES;
        setState({ kind: "text", text, truncated });
      } catch (e) {
        if (!cancelled) setState({ kind: "error", message: e instanceof Error ? e.message : String(e) });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [instance, datasetId, file.id, file.size]);

  const muted = { fontSize: 13, color: "rgba(237,236,234,0.55)", margin: 0 };

  return (
    <ModalShell onClose={onClose} width={900} label={`Content of ${file.name}`}>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <h2 style={{ flex: 1, fontSize: 16, fontWeight: 700, color: "#EDECEA", margin: 0, wordBreak: "break-all" }}>{file.name}</h2>
        {state.kind === "text" && (
          <button
            className="cursor-pointer"
            style={smallButton}
            onClick={() => {
              void navigator.clipboard?.writeText(state.text).then(() => setCopied(true));
            }}
          >
            {copied ? "Copied" : "Copy"}
          </button>
        )}
        <button className="cursor-pointer" style={smallButton} onClick={onClose}>Close</button>
      </div>
      {state.kind === "loading" && (
        <div style={{ display: "flex", justifyContent: "center", padding: 24 }}>
          <Loader size={20} color="#BC9BFF" />
        </div>
      )}
      {state.kind === "error" && <p style={muted}>Could not load this file ({state.message}).</p>}
      {state.kind === "binary" && <p style={muted}>This file is not plain text and cannot be shown here.</p>}
      {state.kind === "text" && (
        <>
          {state.truncated && <p style={muted}>Showing the first 1 MB only.</p>}
          <pre
            style={{
              margin: 0,
              maxHeight: "65vh",
              overflow: "auto",
              whiteSpace: "pre-wrap",
              wordBreak: "break-word",
              background: "rgba(0,0,0,0.35)",
              border: "1px solid rgba(255,255,255,0.08)",
              borderRadius: 8,
              padding: 16,
              fontSize: 13,
              lineHeight: 1.55,
              color: "#EDECEA",
              fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
            }}
          >
            {state.text || "(empty file)"}
          </pre>
        </>
      )}
    </ModalShell>
  );
}
