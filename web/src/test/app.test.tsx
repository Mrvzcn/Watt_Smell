import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { renderApp, testUser } from './renderApp'

describe('yetki ve menü', () => {
  it('giriş yapmamış kullanıcıyı girişe yönlendirir', async () => {
    renderApp('/dashboard', null)
    expect(await screen.findByRole('heading', { name: 'Tekrar hoş geldin' })).toBeInTheDocument()
  })

  it('Admin Paneli yalnızca admin rolüne görünür', async () => {
    renderApp('/dashboard')
    const nav = await screen.findByRole('navigation', { name: 'Ana menü' })
    expect(within(nav).queryByText('Admin Paneli')).not.toBeInTheDocument()
  })

  it('admin menüde Admin Paneli görür', async () => {
    renderApp('/dashboard', { ...testUser, role: 'admin' })
    const nav = await screen.findByRole('navigation', { name: 'Ana menü' })
    expect(within(nav).getByText('Admin Paneli')).toBeInTheDocument()
  })

  it('kullanıcı /admin adresine girerse Dashboard açılır', async () => {
    renderApp('/admin')
    expect(await screen.findByRole('heading', { name: /Merhaba, Merve/ })).toBeInTheDocument()
  })
})

describe('Analiz Sonuçları', () => {
  const A = '/analyses/a_20261214_2312'

  it('koku filtresi ve geri bildirim sayacı çalışır', async () => {
    const user = userEvent.setup()
    renderApp(A)
    expect(await screen.findAllByRole('article')).toHaveLength(6)

    await user.click(screen.getByRole('button', { name: /^Sensör/ }))
    expect(screen.getAllByRole('article')).toHaveLength(2)

    await user.click(screen.getAllByRole('button', { name: 'Uyarı doğru' })[0])
    expect(screen.getByText('1 / 6 uyarı değerlendirildi')).toBeInTheDocument()
  })

  it('şüpheli uyarı yok sayılır ve geri alınır', async () => {
    const user = userEvent.setup()
    renderApp(A)
    expect(await screen.findAllByRole('article')).toHaveLength(6)
    expect(screen.getByText('1 uyarı şüpheli.')).toBeInTheDocument()
    // Yalnızca şüpheli uyarılar yok sayılabilir
    expect(screen.getAllByRole('button', { name: 'Yok say' })).toHaveLength(1)

    const card = screen.getByText(/navigasyon servisiyse/).closest('article')!
    expect(within(card).getByText('Şüpheli')).toBeInTheDocument()
    await user.click(within(card).getByRole('button', { name: 'Yok say' }))
    expect(screen.getAllByRole('article')).toHaveLength(5)
    expect(screen.getByText('0 / 5 uyarı değerlendirildi')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /Yok sayılanları göster/ }))
    expect(screen.getByText('Yok sayıldı')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Geri al' }))
    expect(screen.getAllByRole('article')).toHaveLength(6)
    expect(screen.queryByRole('button', { name: /Yok sayılanları/ })).not.toBeInTheDocument()
  })

  it('düzeltmesi olmayan uyarıyı ve okunamayan dosyaları gösterir', async () => {
    renderApp(A)
    expect(await screen.findAllByRole('link', { name: 'Düzeltme önerisi yok' })).toHaveLength(2)
    expect(screen.getAllByRole('link', { name: /Düzeltmeyi gör/ })).toHaveLength(4)
    const errors = screen.getByRole('region', { name: 'Okunamayan dosyalar' })
    expect(within(errors).getByText('OldParser.java')).toBeInTheDocument()
  })

  it('düzeltme ekranı önce/sonra kodu ve uygula/geri al gösterir', async () => {
    const user = userEvent.setup()
    renderApp(A + '/fix/f1')
    expect(await screen.findByText('Kural: WakeLockNotReleased')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Düzeltmeyi uygula' }))
    expect(await screen.findByText('Düzeltme uygulandı')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /Geri al/ }))
    expect(await screen.findByRole('button', { name: 'Düzeltmeyi uygula' })).toBeInTheDocument()
  })

  it('düzeltmesi olmayan uyarıda uygula düğmesi yoktur', async () => {
    renderApp(A + '/fix/f4')
    expect(await screen.findByRole('heading', { name: 'Düzeltme önerisi yok' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Düzeltmeyi uygula' })).not.toBeInTheDocument()
  })
})
