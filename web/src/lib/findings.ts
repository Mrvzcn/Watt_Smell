import type { Finding, FixRange } from '@/domain/types'
import { splitLines } from './diff'

/** Düzeltme önerisi olan bulgu: `after` ve `fix` ikisi birlikte doludur. */
export type FixableFinding = Finding & { after: string; fix: FixRange }

export function hasFix(finding: Finding): finding is FixableFinding {
  return finding.fix !== null && finding.after !== null
}

/**
 * `before` parçasının ilk satırının dosyadaki numarası.
 * Düzeltme varsa `before` = fix aralığının satırları, yoksa line–end_line (docs/veri-bicimi.md).
 */
export function snippetStartLine(finding: Finding): number {
  return finding.fix?.start_line ?? finding.line
}

/** `before` parçasında uyarının başladığı satırın sırası (0'dan) */
export function flaggedIndex(finding: Finding): number {
  const lines = splitLines(finding.before)
  const idx = finding.line - snippetStartLine(finding)
  return Math.min(Math.max(idx, 0), lines.length - 1)
}

/** Sonuç kartında gösterilen tek satırlık kod */
export function flaggedCode(finding: Finding): string {
  return splitLines(finding.before)[flaggedIndex(finding)].trim()
}

export function fileName(path: string): string {
  return path.split('/').pop() ?? path
}
