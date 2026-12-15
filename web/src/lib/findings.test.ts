import { describe, expect, it } from 'vitest'
import { sampleResult } from '@/api/mockData'
import { lineDiff } from './diff'
import { fileName, flaggedCode, hasFix, snippetStartLine } from './findings'

const byId = (id: string) => sampleResult.findings.find((f) => f.id === id)!

describe('örnek sonuç (docs/sample-result.json, biçim 1.0)', () => {
  it('her bulgu ortak biçime uyar', () => {
    expect(sampleResult.schema_version).toBe('1.0')
    for (const f of sampleResult.findings) {
      expect(['wakelock', 'location', 'sensor']).toContain(f.smell)
      expect(['high', 'medium', 'low']).toContain(f.severity)
      expect(['confirmed', 'suspicious']).toContain(f.status)
      expect(f.line).toBeGreaterThan(0)
      expect(f.end_line).toBeGreaterThanOrEqual(f.line)
      // after ve fix ya ikisi birlikte dolu ya ikisi birlikte null
      expect(f.after === null).toBe(f.fix === null)
    }
  })

  it('kod parçasının başladığı satırı fix aralığından alır', () => {
    expect(snippetStartLine(byId('f1'))).toBe(42)
    expect(flaggedCode(byId('f1'))).toBe('wakeLock.acquire()')
  })

  it('düzeltmesi olmayan bulguda parça line satırından başlar', () => {
    const f = byId('f6')
    expect(hasFix(f)).toBe(false)
    expect(snippetStartLine(f)).toBe(44)
    expect(flaggedCode(f)).toContain('registerListener')
  })

  it('WakeLock düzeltmesinde 2 satır silinir, 6 satır eklenir', () => {
    const f = byId('f1')
    if (!hasFix(f)) throw new Error('f1 düzeltmeli olmalı')
    const d = lineDiff(f.before, f.after)
    expect(d.before.filter((l) => l.kind === 'del')).toHaveLength(2)
    expect(d.after.filter((l) => l.kind === 'add')).toHaveLength(6)
  })

  it('dosya adını yoldan ayırır', () => {
    expect(fileName('app/src/main/A.kt')).toBe('A.kt')
  })
})
