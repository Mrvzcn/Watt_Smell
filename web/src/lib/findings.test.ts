import { describe, expect, it } from 'vitest'
import { sampleResult } from '@/api/mockData'
import { lineDiff } from './diff'
import { fileName, flaggedCode, snippetStartLine } from './findings'

const byId = (id: string) => sampleResult.findings.find((f) => f.id === id)!

describe('örnek sonuç (docs/sample-result.json)', () => {
  it('her bulgu ortak biçime uyar', () => {
    for (const f of sampleResult.findings) {
      expect(['WakeLock', 'Location', 'Sensor']).toContain(f.smell)
      expect(['high', 'medium', 'suspicious']).toContain(f.severity)
      expect(f.line).toBeGreaterThan(0)
      expect(f.before.length).toBeGreaterThan(0)
      expect(f.after).not.toEqual(f.before)
    }
  })

  it('kod parçasının başladığı satırı uyarı satırından hesaplar', () => {
    // SyncService.kt: acquire() 42. satırda, parçanın 3. satırı → parça 40'tan başlar
    expect(snippetStartLine(byId('f_1'))).toBe(40)
    expect(flaggedCode(byId('f_1'))).toBe('wakeLock.acquire()')
  })

  it('WakeLock düzeltmesinde 2 satır silinir, 6 satır eklenir', () => {
    const d = lineDiff(byId('f_1').before, byId('f_1').after)
    expect(d.before.filter((l) => l.kind === 'del')).toHaveLength(2)
    expect(d.after.filter((l) => l.kind === 'add')).toHaveLength(6)
  })

  it('dosya adını yoldan ayırır', () => {
    expect(fileName('app/src/main/A.kt')).toBe('A.kt')
  })
})
