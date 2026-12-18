import { afterEach, describe, expect, it } from 'vitest'
import { readSession, readToken, writeSession } from './session'

const oturum = { user: { id: '1', name: 'Ayşe', email: 'ayse@ornek.com', role: 'user' as const }, token: 'jwt-1' }

afterEach(() => {
  localStorage.clear()
  sessionStorage.clear()
})

describe('oturum saklama', () => {
  it('"beni hatırla" seçiliyse localStorage, değilse sessionStorage kullanır', () => {
    writeSession(oturum, true)
    expect(localStorage.length).toBe(1)
    writeSession(oturum, false)
    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(1)
    expect(readSession()).toEqual(oturum)
    expect(readToken()).toBe('jwt-1')
  })

  it('çıkışta oturum silinir', () => {
    writeSession(oturum, true)
    writeSession(null, false)
    expect(readSession()).toBeNull()
    expect(readToken()).toBeNull()
  })

  it('token içermeyen eski biçimdeki oturumu geçersiz sayar', () => {
    localStorage.setItem('wattsmell.session', JSON.stringify(oturum.user))
    expect(readSession()).toBeNull()
  })
})
