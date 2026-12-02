/**
 * Local addition (cognee-memory): row names for hashed "text_<md5>" blobs.
 *
 * A document that names itself (a Markdown heading, or a front-matter
 * `title:`) is shown by that title. A Hermes session memory is shown by its
 * session. Anything else keeps its unique stored name.
 */
import type { TextBlobDescription } from "./describeTextBlob";

const TITLE_MAX = 80;
const SCAN_LINES = 40;

function clip(text: string): string {
  const t = text.trim().replace(/\s+/g, " ");
  return t.length > TITLE_MAX ? `${t.slice(0, TITLE_MAX).trimEnd()}…` : t;
}

/** The document's own title, or null when it does not declare one. */
export function headingTitle(raw: string): string | null {
  const lines = raw.replace(/^﻿/, "").split("\n", SCAN_LINES);
  for (const line of lines) {
    const m = line.match(/^#{1,6}\s+(.+?)\s*#*\s*$/);
    if (m && m[1].trim()) return clip(m[1]);
  }
  for (const line of lines) {
    const m = line.match(/^title:\s*["']?(.+?)["']?\s*$/i);
    if (m && m[1].trim()) return clip(m[1]);
  }
  return null;
}

/** Row label for a hashed blob: its title, its session, or its unique name. */
export function docTitle(description: TextBlobDescription | null | undefined, name: string): string {
  if (description?.kind === "memory") return `Memory · ${description.sessionId}`;
  if (description?.kind === "text" && description.heading) return description.heading;
  return name;
}
