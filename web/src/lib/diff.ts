export type DiffKind = 'same' | 'del' | 'add'

export interface DiffLine {
  kind: DiffKind
  text: string
}

/**
 * Satır bazlı fark (en uzun ortak alt dizi). Önce / sonra kod parçaları küçük
 * olduğu için O(n·m) yeterlidir.
 */
export function lineDiff(before: string, after: string): { before: DiffLine[]; after: DiffLine[] } {
  const a = splitLines(before)
  const b = splitLines(after)
  const n = a.length
  const m = b.length
  const lcs: number[][] = Array.from({ length: n + 1 }, () => new Array<number>(m + 1).fill(0))
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      lcs[i][j] = a[i] === b[j] ? lcs[i + 1][j + 1] + 1 : Math.max(lcs[i + 1][j], lcs[i][j + 1])
    }
  }
  const left: DiffLine[] = []
  const right: DiffLine[] = []
  let i = 0
  let j = 0
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      left.push({ kind: 'same', text: a[i++] })
      right.push({ kind: 'same', text: b[j++] })
    } else if (lcs[i + 1][j] >= lcs[i][j + 1]) {
      left.push({ kind: 'del', text: a[i++] })
    } else {
      right.push({ kind: 'add', text: b[j++] })
    }
  }
  while (i < n) left.push({ kind: 'del', text: a[i++] })
  while (j < m) right.push({ kind: 'add', text: b[j++] })
  return { before: left, after: right }
}

export function splitLines(code: string): string[] {
  return code.replace(/\r\n?/g, '\n').split('\n')
}
