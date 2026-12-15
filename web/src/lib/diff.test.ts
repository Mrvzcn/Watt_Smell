import { describe, expect, it } from 'vitest'
import { lineDiff } from './diff'

describe('lineDiff', () => {
  it('silinen ve eklenen satırları işaretler', () => {
    const { before, after } = lineDiff('a\nb\nc', 'a\nx\nc')
    expect(before.map((l) => l.kind)).toEqual(['same', 'del', 'same'])
    expect(after.map((l) => l.kind)).toEqual(['same', 'add', 'same'])
  })

  it('yalnızca ekleme olduğunda önce tarafında değişiklik göstermez', () => {
    const { before, after } = lineDiff('a\nb', 'a\nb\n\nc')
    expect(before.every((l) => l.kind === 'same')).toBe(true)
    expect(after.filter((l) => l.kind === 'add')).toHaveLength(2)
  })

  it('Windows satır sonlarını aynı sayar', () => {
    const { before } = lineDiff('a\r\nb', 'a\nb')
    expect(before.every((l) => l.kind === 'same')).toBe(true)
  })
})
