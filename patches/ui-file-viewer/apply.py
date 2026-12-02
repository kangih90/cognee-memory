"""Apply the local "view file content" patch to the vendored Cognee UI.

Usage: python3 apply.py <cognee-ui dir>
Idempotent: each part is skipped if it is already applied.

Adds a raw-text viewer (FileContentModal) reachable from:
  1. Datasets page, documents panel (DocumentList)  -> click the file name
  2. Dataset detail page /datasets/<id> (FilesTable) -> click the file name
"""
import shutil
import sys
from pathlib import Path

ui = Path(sys.argv[1])
here = Path(__file__).resolve().parent
ds = ui / "src/app/(app)/datasets"
d = ds / "[id]"


def sub(path: Path, old: str, new: str) -> None:
    s = path.read_text()
    n = s.count(old)
    if n != 1:
        sys.exit(f"{path.name}: expected 1 match, found {n}: {old[:70]!r}")
    path.write_text(s.replace(old, new))


shutil.copy(here / "FileContentModal.tsx", d / "partials/FileContentModal.tsx")

# ---------------------------------------------------------------- 1. Datasets page
dl = ds / "partials/DocumentList.tsx"
dpanel = ds / "partials/DocumentsPanel.tsx"
if "onView" in dl.read_text():
    print("datasets page: already applied")
else:
    sub(dl, "  docs,\n  onDelete,\n}: {\n  docs: T[];\n  onDelete: (doc: T) => void;\n",
        "  docs,\n  onDelete,\n  onView,\n}: {\n  docs: T[];\n  onDelete: (doc: T) => void;\n"
        "  /** Local addition: open the raw-content viewer for a document. */\n"
        "  onView?: (doc: T) => void;\n")
    sub(dl,
        '            <span style={{ flex: 1, fontSize: 13, color: "#EDECEA", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{displayName}</span>\n',
        "            {onView && !repository ? (\n"
        "              <span\n"
        '                role="button"\n'
        "                tabIndex={0}\n"
        "                onClick={() => onView(doc)}\n"
        '                onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onView(doc); } }}\n'
        '                className="hover:underline"\n'
        '                title="Click to view content"\n'
        '                style={{ flex: 1, fontSize: 13, color: "#EDECEA", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", cursor: "pointer" }}\n'
        "              >{displayName}</span>\n"
        "            ) : (\n"
        '              <span style={{ flex: 1, fontSize: 13, color: "#EDECEA", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{displayName}</span>\n'
        "            )}\n")

    sub(dpanel, 'import DocumentList, { type DocRow } from "./DocumentList";\n',
        'import DocumentList, { type DocRow } from "./DocumentList";\n'
        'import FileContentModal from "../[id]/partials/FileContentModal";\n'
        'import { useCogniInstance } from "@/modules/tenant/TenantProvider";\n'
        'import { decodeFilename } from "@/utils/fileFormat";\n')
    sub(dpanel, "  const [isDragOver, setIsDragOver] = useState(false);\n",
        "  const [isDragOver, setIsDragOver] = useState(false);\n"
        "  const { cogniInstance } = useCogniInstance();\n"
        "  const [viewDoc, setViewDoc] = useState<T | null>(null);\n")
    sub(dpanel, "<DocumentList docs={docs} onDelete={onDeleteDoc} />",
        "<DocumentList docs={docs} onDelete={onDeleteDoc} onView={setViewDoc} />")
    s = dpanel.read_text()
    tail = "    </>\n  );\n}\n"
    if not s.endswith(tail):
        sys.exit("DocumentsPanel.tsx: unexpected file ending")
    dpanel.write_text(s[: -len(tail)]
        + "      {viewDoc && selectedId && cogniInstance && (\n"
        + "        <FileContentModal\n"
        + "          instance={cogniInstance}\n"
        + "          datasetId={selectedId}\n"
        + "          file={{ id: viewDoc.id, name: decodeFilename(viewDoc.name), size: viewDoc.size ?? viewDoc.dataSize }}\n"
        + "          onClose={() => setViewDoc(null)}\n"
        + "        />\n"
        + "      )}\n"
        + tail)
    print("datasets page: applied")

# ---------------------------------------------------------- 2. Dataset detail page
ft = d / "partials/FilesTable.tsx"
dp = d / "DatasetDetailPage.tsx"
if "onView" in ft.read_text():
    print("detail page: already applied")
else:
    sub(ft, "  onDelete,\n  onUploadClick,", "  onDelete,\n  onView,\n  onUploadClick,")
    sub(ft, "  onDelete: (id: string) => void;\n",
        "  onDelete: (id: string) => void;\n"
        "  /** Local addition: open the raw-content viewer for a file. */\n"
        "  onView?: (id: string) => void;\n")
    sub(ft,
        '                <span title={repository ?? undefined} style={{ fontSize: 13, fontWeight: 500, color: "#EDECEA" }}>{displayName}</span>\n',
        "                onView && !repository ? (\n"
        "                  <span\n"
        '                    role="button"\n'
        "                    tabIndex={0}\n"
        "                    onClick={() => onView(file.id)}\n"
        '                    onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onView(file.id); } }}\n'
        '                    className="hover:underline"\n'
        '                    title="Click to view content"\n'
        '                    style={{ fontSize: 13, fontWeight: 500, color: "#EDECEA", cursor: "pointer" }}\n'
        "                  >{displayName}</span>\n"
        "                ) : (\n"
        '                  <span title={repository ?? undefined} style={{ fontSize: 13, fontWeight: 500, color: "#EDECEA" }}>{displayName}</span>\n'
        "                )\n")

    sub(dp, 'import FilesTable from "./partials/FilesTable";\n',
        'import FilesTable from "./partials/FilesTable";\nimport FileContentModal from "./partials/FileContentModal";\n')
    sub(dp, "import describeTextBlob, { blobsToRead, connectorRepository, type TextBlobDescription }",
        "import describeTextBlob, { blobsToRead, connectorRepository, needsContentRead, textBlobLabel, type TextBlobDescription }")
    sub(dp, "  const [deleteFileTarget, setDeleteFileTarget] = useState<FileEntry | null>(null);\n",
        "  const [deleteFileTarget, setDeleteFileTarget] = useState<FileEntry | null>(null);\n"
        "  const [viewFileTarget, setViewFileTarget] = useState<FileEntry | null>(null);\n")
    sub(dp, "        onDelete={(id) => setDeleteFileTarget(filtered.find((f) => f.id === id) ?? null)}\n",
        "        onDelete={(id) => setDeleteFileTarget(filtered.find((f) => f.id === id) ?? null)}\n"
        "        onView={(id) => setViewFileTarget(filtered.find((f) => f.id === id) ?? null)}\n")
    sub(dp, "      {deleteFileTarget && (\n",
        "      {viewFileTarget && cogniInstance && (\n"
        "        <FileContentModal\n"
        "          instance={cogniInstance}\n"
        "          datasetId={datasetId}\n"
        "          file={{\n"
        "            id: viewFileTarget.id,\n"
        "            name: needsContentRead(viewFileTarget) ? textBlobLabel(blobDescriptions[viewFileTarget.id]) : decodeFilename(viewFileTarget.name),\n"
        "            size: viewFileTarget.size,\n"
        "          }}\n"
        "          onClose={() => setViewFileTarget(null)}\n"
        "        />\n"
        "      )}\n"
        "      {deleteFileTarget && (\n")
    print("detail page: applied")

# ------------------------------------------- 3. Titles for hashed text_ documents
# A document with its own heading / front-matter title is listed by that title;
# a session memory by its session; anything else keeps its unique text_ name.
mods = ui / "src/modules/datasets"
shutil.copy(here / "docTitle.ts", mods / "docTitle.ts")
shutil.copy(here / "useBlobDescriptions.ts", mods / "useBlobDescriptions.ts")
if "docTitle" in ft.read_text():
    print("titles: already applied")
else:
    dtb = mods / "describeTextBlob.ts"
    dtb.write_text('import { headingTitle } from "./docTitle";\n' + dtb.read_text())
    sub(dtb, '  | { kind: "text"; title: string };', '  | { kind: "text"; title: string; heading?: string | null };')
    sub(dtb, '  return { kind: "text", title: firstLineTitle(raw) };',
        '  return { kind: "text", title: firstLineTitle(raw), heading: headingTitle(raw) };')

    sub(ft, 'textBlobLabel, type TextBlobDescription } from "@/modules/datasets/describeTextBlob";\n',
        'type TextBlobDescription } from "@/modules/datasets/describeTextBlob";\n'
        'import { docTitle } from "@/modules/datasets/docTitle";\n')
    sub(ft, "(isBlob ? textBlobLabel(description) : decodeURIComponent(file.name))",
        "(isBlob ? docTitle(description, file.name) : decodeURIComponent(file.name))")

    sub(dp, "needsContentRead, textBlobLabel, type TextBlobDescription }", "needsContentRead, type TextBlobDescription }")
    sub(dp, 'import FileContentModal from "./partials/FileContentModal";\n',
        'import FileContentModal from "./partials/FileContentModal";\nimport { docTitle } from "@/modules/datasets/docTitle";\n')
    sub(dp, "textBlobLabel(blobDescriptions[viewFileTarget.id])", "docTitle(blobDescriptions[viewFileTarget.id], viewFileTarget.name)")

    sub(dl, 'import { connectorRepository } from "@/modules/datasets/describeTextBlob";\n',
        'import { connectorRepository, needsContentRead, type TextBlobDescription } from "@/modules/datasets/describeTextBlob";\n'
        'import { docTitle } from "@/modules/datasets/docTitle";\n')
    sub(dl, "  onView,\n}: {", "  onView,\n  descriptions,\n}: {")
    sub(dl, "  onView?: (doc: T) => void;\n",
        "  onView?: (doc: T) => void;\n"
        "  /** Local addition: what each hashed blob turned out to be (for its title). */\n"
        "  descriptions?: Record<string, TextBlobDescription | null>;\n")
    sub(dl, "const displayName = repository ?? decodeFilename(doc.name);",
        "const displayName = repository ?? (needsContentRead(doc) ? docTitle(descriptions?.[doc.id], decodeFilename(doc.name)) : decodeFilename(doc.name));")
    sub(dl, "getExtMeta(displayName, doc.extension)", "getExtMeta(decodeFilename(doc.name), doc.extension)")

    sub(dpanel, 'import { decodeFilename } from "@/utils/fileFormat";\n',
        'import { decodeFilename } from "@/utils/fileFormat";\n'
        'import useBlobDescriptions from "@/modules/datasets/useBlobDescriptions";\n'
        'import { docTitle } from "@/modules/datasets/docTitle";\n')
    sub(dpanel, "  const [viewDoc, setViewDoc] = useState<T | null>(null);\n",
        "  const [viewDoc, setViewDoc] = useState<T | null>(null);\n"
        "  const blobDescriptions = useBlobDescriptions(cogniInstance, selectedId, docs);\n")
    sub(dpanel, "onView={setViewDoc} />", "onView={setViewDoc} descriptions={blobDescriptions} />")
    sub(dpanel, "name: decodeFilename(viewDoc.name)", "name: docTitle(blobDescriptions[viewDoc.id], decodeFilename(viewDoc.name))")
    print("titles: applied")
