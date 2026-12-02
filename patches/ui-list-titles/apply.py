"""Apply the local "titles for text_ documents" patch to a newer vendored Cognee UI.

Usage: python3 apply.py <cognee-ui dir>
Idempotent: each part is skipped if it is already applied. Every edit must
match exactly once, otherwise the script stops before writing that file.

For UI trees that already ship the raw preview (RawPreviewModal) and title
hashed blobs on the dataset detail page, but still list "text_<md5>" names on
the Datasets page. (Older trees without the preview: use ../ui-file-viewer.)

  1. describeTextBlob.ts - a document's own title (first Markdown heading, else
     front-matter `title:`) wins over its first line. Used by both pages.
  2. Datasets page list   - reads each hashed blob's head once and shows its
     title (or "Memory - <session>"); titles are remembered in localStorage.
"""
import shutil
import sys
from pathlib import Path

if len(sys.argv) != 2:
    sys.exit("usage: python3 apply.py <cognee-ui dir>")
ui = Path(sys.argv[1]).expanduser()
here = Path(__file__).resolve().parent
mods = ui / "src/modules/datasets"
parts = ui / "src/app/(app)/datasets/partials"
for p in (mods / "describeTextBlob.ts", parts / "DocumentList.tsx", parts / "DocumentsPanel.tsx"):
    if not p.is_file():
        sys.exit(f"not a supported cognee-ui tree: missing {p}")


def edit(path: Path, pairs: list[tuple[str, str]]) -> None:
    """Apply all replacements in memory first, then write once."""
    s = path.read_text()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            sys.exit(f"{path.name}: expected 1 match, found {n}: {old[:70]!r}")
        s = s.replace(old, new)
    path.write_text(s)


# The reader hook is shared with the ui-file-viewer patch (same API in both trees).
shutil.copy(here.parent / "ui-file-viewer/useBlobDescriptions.ts", mods / "useBlobDescriptions.ts")

# ------------------------------------------------- 1. declared titles first
dtb = mods / "describeTextBlob.ts"
if "declaredTitle" in dtb.read_text():
    print("declared titles: already applied")
else:
    edit(dtb, [
        ("function firstLineTitle(raw: string): string {",
         "/**\n"
         " * Local addition (cognee-memory): the title a document gives itself — its first\n"
         " * Markdown heading, else a front-matter `title:` — or null when it declares none.\n"
         " * Preferred over the first line, which for front-matter documents is \"---\"/\"name: …\".\n"
         " */\n"
         "export function declaredTitle(raw: string): string | null {\n"
         "  const lines = raw.replace(/^\\uFEFF/, \"\").split(\"\\n\", 40);\n"
         "  for (const line of lines) {\n"
         "    const m = line.match(/^#{1,6}\\s+(.+?)\\s*#*\\s*$/);\n"
         "    if (m && m[1].trim()) return clipTitle(m[1].trim().replace(/\\s+/g, \" \"));\n"
         "  }\n"
         "  for (const line of lines) {\n"
         "    const m = line.match(/^title:\\s*[\"']?(.+?)[\"']?\\s*$/i);\n"
         "    if (m && m[1].trim()) return clipTitle(m[1].trim().replace(/\\s+/g, \" \"));\n"
         "  }\n"
         "  return null;\n"
         "}\n"
         "\n"
         "function firstLineTitle(raw: string): string {"),
        ('  return { kind: "text", title: firstLineTitle(raw) };',
         '  return { kind: "text", title: declaredTitle(raw) ?? firstLineTitle(raw) };'),
    ])
    print("declared titles: applied")

# ------------------------------------------------- 2. Datasets page list
dl = parts / "DocumentList.tsx"
dp = parts / "DocumentsPanel.tsx"
if "descriptions?:" in dl.read_text():
    print("datasets list titles: already applied")
else:
    edit(dl, [
        ('import { connectorRepository } from "@/modules/datasets/describeTextBlob";',
         'import { connectorRepository, needsContentRead, textBlobLabel, type TextBlobDescription } from "@/modules/datasets/describeTextBlob";'),
        ("  onOpen,\n}: {", "  onOpen,\n  descriptions,\n}: {"),
        ("  onOpen?: (doc: T, displayName: string) => void;\n}): ReactElement {",
         "  onOpen?: (doc: T, displayName: string) => void;\n"
         "  /** Local addition (cognee-memory): what each hashed text blob turned out to be, for its title. */\n"
         "  descriptions?: Record<string, TextBlobDescription | null>;\n"
         "}): ReactElement {"),
        ("        const displayName = repository ?? decodeFilename(doc.name);\n"
         "        const meta = repository ? REPOSITORY_META : getExtMeta(displayName, doc.extension);",
         "        const fileName = decodeFilename(doc.name);\n"
         "        // A hashed text blob shows its title once read; until then (or if it has none) its stored name.\n"
         "        const description = needsContentRead(doc) ? descriptions?.[doc.id] : undefined;\n"
         "        const titled = description && (description.kind === \"memory\" || description.title) ? textBlobLabel(description) : null;\n"
         "        const displayName = repository ?? titled ?? fileName;\n"
         "        const meta = repository ? REPOSITORY_META : getExtMeta(fileName, doc.extension);"),
    ])
    edit(dp, [
        ('import DocumentList, { type DocRow } from "./DocumentList";',
         'import DocumentList, { type DocRow } from "./DocumentList";\n'
         'import { useCogniInstance } from "@/modules/tenant/TenantProvider";\n'
         'import useBlobDescriptions from "@/modules/datasets/useBlobDescriptions";'),
        ("  const [isDragOver, setIsDragOver] = useState(false);\n",
         "  const [isDragOver, setIsDragOver] = useState(false);\n"
         "  // Local addition (cognee-memory): titles for hashed text blobs in the list.\n"
         "  const { cogniInstance } = useCogniInstance();\n"
         "  const blobDescriptions = useBlobDescriptions(cogniInstance, selectedId, docs);\n"),
        ("<DocumentList docs={docs} onDelete={onDeleteDoc} onOpen={onOpenDoc} />",
         "<DocumentList docs={docs} onDelete={onDeleteDoc} onOpen={onOpenDoc} descriptions={blobDescriptions} />"),
    ])
    print("datasets list titles: applied")
