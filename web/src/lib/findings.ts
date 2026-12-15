import { SMELLS } from '@/domain/smells'
import type { Finding } from '@/domain/types'
import { splitLines } from './diff'

/**
 * `before` parçasında uyarının işaret ettiği satırın sırası.
 * Parça bağlam satırları içerebilir; kaynağı açan çağrının (acquire, registerListener…)
 * geçtiği ilk satır esas alınır, bulunamazsa ilk satır.
 */
export function flaggedIndex(finding: Finding): number {
  const lines = splitLines(finding.before)
  const openers = SMELLS[finding.smell].openers
  const idx = lines.findIndex((l) => openers.some((o) => l.includes(o)))
  return idx === -1 ? 0 : idx
}

/** `before` parçasının ilk satırının dosyadaki numarası */
export function snippetStartLine(finding: Finding): number {
  return Math.max(1, finding.line - flaggedIndex(finding))
}

/** Sonuç kartında gösterilen tek satırlık kod */
export function flaggedCode(finding: Finding): string {
  return splitLines(finding.before)[flaggedIndex(finding)].trim()
}

export function fileName(path: string): string {
  return path.split('/').pop() ?? path
}
