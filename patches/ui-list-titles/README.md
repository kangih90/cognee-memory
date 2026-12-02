# ui-list-titles

Shows readable titles instead of `text_<md5>` names on the **Datasets page list** of a newer
vendored Cognee UI. On a first visit the hashed names are visible for a few seconds while the
titles load. After that the titles are remembered in the browser (localStorage) and appear
immediately.

## Which patch for which UI tree

| UI tree | Patch |
|---|---|
| No raw preview (no `src/app/(app)/datasets/partials/RawPreviewModal.tsx`) | `../ui-file-viewer` (adds the viewer and titles) |
| Already has `RawPreviewModal.tsx` and titles blobs on the detail page | this patch |

Both trees may carry the same `.source-ref` (`dcb8d7c…`) and still differ, so check the files, not the
tag. Applying the wrong patch fails safely: every edit must match exactly once, or the script stops.

## What it changes

1. `src/modules/datasets/describeTextBlob.ts`: a document's own title (its first Markdown heading,
   otherwise a front-matter `title:`) is preferred over its first line. Hermes session memories stay
   `Memory · <session id>`. The detail page uses the same rule.
2. `src/modules/datasets/useBlobDescriptions.ts`: copied from `../ui-file-viewer/` (shared file).
   It reads the first 8 KB of each hashed blob, six at a time, **at most once per blob per dataset**,
   and remembers titles in localStorage under `cognee-memory:blob-titles:v1` (max 5000 entries).
   Bump the key when the title rules change.
3. `src/app/(app)/datasets/partials/DocumentList.tsx` and `DocumentsPanel.tsx`: the list shows the
   title once it is read, and the stored name until then.

## Apply

```sh
python3 patches/ui-list-titles/apply.py ~/cognee/cognee-ui
# then rebuild the UI image and replace only the UI container, e.g.:
cd ~/cognee/deploy
docker compose --env-file /dev/null -p cognee-ui -f docker-compose.ui.yml build frontend
docker compose --env-file /dev/null -p cognee-ui -f docker-compose.ui.yml up -d --no-build frontend
```

The script is idempotent: a second run prints `already applied` and only re-copies the shared hook.
After a rebuild, open the UI in a **new tab**. A tab still running the old JS can look hung.

## Known pitfall (fixed)

An earlier version of the reader hook re-ran after every result and started another pass over the
blobs still in flight. Cancelling a run only dropped its results, while its requests kept going.
Requests grew roughly as N²/2 and the Datasets page hung. The `requested` set in the shared hook
prevents this.
