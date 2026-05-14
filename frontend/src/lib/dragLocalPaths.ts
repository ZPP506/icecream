/** Convert file:// URL to a local filesystem path where possible (browser-dependent). */
export function fileUrlToLocalPath(fileUrl: string): string | null {
  try {
    const u = new URL(fileUrl.trim())
    if (u.protocol !== 'file:') return null
    let pathname = decodeURIComponent(u.pathname.replace(/\+/g, ' '))
    // Windows: file:///C:/path → pathname "/C:/path"
    if (/^\/[a-zA-Z]:\//.test(pathname)) pathname = pathname.slice(1)
    return pathname || null
  } catch {
    return null
  }
}

function appendUriList(uriList: string, out: string[]) {
  for (const rawLine of uriList.split(/\r?\n/)) {
    const line = rawLine.trim()
    if (!line || line.startsWith('#')) continue
    const main = line.split('\t')[0]?.trim() ?? line
    const local = fileUrlToLocalPath(main)
    if (local) out.push(local)
  }
}

function appendPlainLines(text: string, out: string[]) {
  const t = text.trim()
  if (!t) return
  for (const line of t.split(/\r?\n/)) {
    const s = line.trim()
    if (!s) continue
    const fromUrl = fileUrlToLocalPath(s)
    out.push(fromUrl ?? s)
  }
}

/** Extract local paths from a drag data transfer without reading file contents. */
export async function pathsFromDataTransfer(dt: DataTransfer): Promise<string[]> {
  const paths: string[] = []

  appendUriList(dt.getData('text/uri-list'), paths)
  appendPlainLines(dt.getData('text/plain'), paths)

  for (const f of Array.from(dt.files)) {
    const p = (f as File & { path?: string }).path
    if (typeof p === 'string' && p.length > 0) paths.push(p)
  }

  const pending: Promise<void>[] = []
  for (const item of Array.from(dt.items)) {
    if (item.kind !== 'string') continue
    pending.push(
      new Promise((resolve) => {
        item.getAsString((s) => {
          appendUriList(s, paths)
          appendPlainLines(s, paths)
          resolve()
        })
      }),
    )
  }
  await Promise.all(pending)

  return [...new Set(paths)]
}
