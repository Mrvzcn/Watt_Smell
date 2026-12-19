import { cleanup, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { renderApp, testUser } from './renderApp'

describe('yetki ve menü', () => {
  it('giriş yapmamış kullanıcıyı girişe yönlendirir', async () => {
    renderApp('/dashboard', null)
    expect(await screen.findByRole('heading', { name: 'Tekrar hoş geldin' })).toBeInTheDocument()
  })

  it('Kullanıcılar ve Geri Bildirimler yalnızca admin rolüne görünür', async () => {
    renderApp('/dashboard')
    const nav = await screen.findByRole('navigation', { name: 'Ana menü' })
    expect(within(nav).queryByText('Kullanıcılar')).not.toBeInTheDocument()
    expect(within(nav).queryByText('Geri Bildirimler')).not.toBeInTheDocument()
  })

  it('admin menüde Kullanıcılar ve Geri Bildirimler görür, Admin Paneli yoktur', async () => {
    renderApp('/dashboard', { ...testUser, role: 'admin' })
    const nav = await screen.findByRole('navigation', { name: 'Ana menü' })
    expect(within(nav).getByText('Kullanıcılar')).toBeInTheDocument()
    expect(within(nav).getByText('Geri Bildirimler')).toBeInTheDocument()
    expect(within(nav).queryByText('Admin Paneli')).not.toBeInTheDocument()
  })

  it('kullanıcı /users adresine girerse Dashboard açılır', async () => {
    renderApp('/users')
    expect(await screen.findByRole('heading', { name: /Merhaba, Merve/ })).toBeInTheDocument()
    expect(await screen.findByText('Projelerindeki enerji kokularının genel durumu.')).toBeInTheDocument()
  })
})

describe('Şifre sıfırlama', () => {
  it('Şifremi unuttum e-postaya bağlantı ister', async () => {
    const user = userEvent.setup()
    renderApp('/login', null)
    await user.type(await screen.findByLabelText(/^E-posta/), 'ali@ornek.com')
    await user.click(screen.getByRole('button', { name: 'Şifremi unuttum' }))
    const dialog = screen.getByRole('dialog', { name: 'Şifremi unuttum' })
    expect(within(dialog).getByLabelText(/^E-posta/)).toHaveValue('ali@ornek.com')
    await user.click(within(dialog).getByRole('button', { name: 'Bağlantı gönder' }))
    expect(await within(dialog).findByText(/sıfırlama bağlantısı gönderdik/)).toBeInTheDocument()
  })

  it('bağlantıdaki token ile yeni şifre kaydedilir', async () => {
    const user = userEvent.setup()
    renderApp('/reset-password?token=abc123def456', null)
    await user.type(await screen.findByLabelText(/^Yeni şifre$/), 'yeni-sifre-1')
    await user.type(screen.getByLabelText(/^Yeni şifre tekrar/), 'baska-sifre')
    await user.click(screen.getByRole('button', { name: 'Şifreyi değiştir' }))
    expect(screen.getByText('Şifreler aynı değil.')).toBeInTheDocument()
    await user.clear(screen.getByLabelText(/^Yeni şifre tekrar/))
    await user.type(screen.getByLabelText(/^Yeni şifre tekrar/), 'yeni-sifre-1')
    await user.click(screen.getByRole('button', { name: 'Şifreyi değiştir' }))
    expect(await screen.findByText(/Şifren değiştirildi/)).toBeInTheDocument()
  })

  it('geçersiz ya da eksik bağlantıda uyarı gösterir', async () => {
    const user = userEvent.setup()
    renderApp('/reset-password', null)
    expect(await screen.findByText(/Bağlantı eksik/)).toBeInTheDocument()
    cleanup()
    renderApp('/reset-password?token=gecersiz', null)
    await user.type(await screen.findByLabelText(/^Yeni şifre$/), 'yeni-sifre-1')
    await user.type(screen.getByLabelText(/^Yeni şifre tekrar/), 'yeni-sifre-1')
    await user.click(screen.getByRole('button', { name: 'Şifreyi değiştir' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('süresi dolmuş')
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

  it('oylar ve puan sayfa yeniden açılınca geri gelir', async () => {
    const user = userEvent.setup()
    renderApp(A)
    expect(await screen.findAllByRole('article')).toHaveLength(6)
    await user.click(screen.getAllByRole('button', { name: 'Uyarı doğru' })[0])
    await user.click(screen.getByRole('button', { name: 'Analizi değerlendir' }))
    await user.click(screen.getByRole('radio', { name: '4 yıldız' }))
    await user.click(screen.getByRole('button', { name: 'Gönder' }))
    expect(await screen.findByText('Teşekkürler!')).toBeInTheDocument()
    cleanup()

    renderApp(A)
    expect(await screen.findByText('1 / 6 uyarı değerlendirildi')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Uyarı doğru' })[0]).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByRole('button', { name: 'Değerlendirmen: 4/5' })).toBeInTheDocument()
  })

  it('👎 sonrası "Neden yanlış?" sorulur, neden kaydedilir ve geri gelir', async () => {
    const user = userEvent.setup()
    renderApp(A)
    expect(await screen.findAllByRole('article')).toHaveLength(6)
    // 👍'de sorulmaz
    await user.click(screen.getAllByRole('button', { name: 'Uyarı doğru' })[0])
    expect(screen.queryByRole('group', { name: 'Neden yanlış?' })).not.toBeInTheDocument()

    await user.click(screen.getAllByRole('button', { name: 'Yanlış uyarı' })[1])
    const box = screen.getByRole('group', { name: 'Neden yanlış?' })
    expect(within(box).getByRole('button', { name: 'Kaydet' })).toBeDisabled()
    await user.click(within(box).getByRole('button', { name: 'Bilinçli kullanım' }))
    await user.type(within(box).getByLabelText('Açıklama (isteğe bağlı)'), 'Navigasyon ekranı')
    await user.click(within(box).getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Bilinçli kullanım')).toBeInTheDocument()
    expect(screen.queryByRole('group', { name: 'Neden yanlış?' })).not.toBeInTheDocument()
    cleanup()

    renderApp(A)
    expect(await screen.findByText('Bilinçli kullanım')).toBeInTheDocument()
    expect(screen.getByText('· Navigasyon ekranı')).toBeInTheDocument()
  })

  it('"Şimdi değil" kutuyu kapatır, oy kalır', async () => {
    const user = userEvent.setup()
    renderApp(A)
    expect(await screen.findAllByRole('article')).toHaveLength(6)
    await user.click(screen.getAllByRole('button', { name: 'Yanlış uyarı' })[0])
    await user.click(screen.getByRole('button', { name: 'Şimdi değil' }))
    expect(screen.queryByRole('group', { name: 'Neden yanlış?' })).not.toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Yanlış uyarı' })[0]).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByRole('button', { name: 'Neden yanlış olduğunu ekle' })).toBeInTheDocument()
  })

  it('örnek veri modunda PDF rapor düğmesi açıklayıcı uyarı verir', async () => {
    const user = userEvent.setup()
    renderApp(A)
    await user.click(await screen.findByRole('button', { name: 'PDF rapor' }))
    expect(await screen.findByText(/yalnızca sunucuya bağlıyken/)).toBeInTheDocument()
  })

  it('proje ve sürüm seçiciyle başka analize geçilir', async () => {
    const user = userEvent.setup()
    const router = renderApp(A)
    const proje = await screen.findByRole('combobox', { name: 'Proje' })
    await screen.findByRole('option', { name: 'SensorDemo' })
    await user.selectOptions(proje, 'SensorDemo')
    expect(router.state.location.pathname).toBe('/analyses/a_121')
    expect(await screen.findByRole('combobox', { name: 'Proje' })).toHaveValue('SensorDemo')

    const surum = screen.getByRole('combobox', { name: 'Sürüm' })
    await screen.findByRole('option', { name: /v0\.2/ })
    await user.selectOptions(surum, 'a_117')
    expect(router.state.location.pathname).toBe('/analyses/a_117')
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

describe('Admin sayfaları', () => {
  const admin = { ...testUser, role: 'admin' as const }

  it("admin'in Dashboard'u sistem genel bakışıdır", async () => {
    renderApp('/dashboard', admin)
    expect(await screen.findByText('Kural isabeti')).toBeInTheDocument()
    expect(screen.getByText('Yanlış uyarı nedenleri')).toBeInTheDocument()
    expect(screen.getByText(/Sistemin genel durumu/)).toBeInTheDocument()
    expect(screen.queryByText('Projelerindeki enerji kokularının genel durumu.')).not.toBeInTheDocument()
  })

  it('menüden Kullanıcılar ve Geri Bildirimler açılır; eski adres yönlenir', async () => {
    const user = userEvent.setup()
    const router = renderApp('/dashboard', admin)
    const nav = await screen.findByRole('navigation', { name: 'Ana menü' })
    await user.click(within(nav).getByText('Geri Bildirimler'))
    expect(router.state.location.pathname).toBe('/feedback')
    expect(await screen.findByText('Uyarı geri bildirimleri')).toBeInTheDocument()
    await user.click(within(nav).getByText('Kullanıcılar'))
    expect(router.state.location.pathname).toBe('/users')
    expect(await screen.findByText('Kullanıcılar ve roller')).toBeInTheDocument()
    cleanup()

    const r2 = renderApp('/admin/kullanicilar', admin)
    expect(await screen.findByText('Kullanıcılar ve roller')).toBeInTheDocument()
    expect(r2.state.location.pathname).toBe('/users')
  })

  it('geri bildirimler varsayılan olarak yalnızca yanlışları gösterir, filtrelenir', async () => {
    const user = userEvent.setup()
    renderApp('/feedback', admin)
    expect(await screen.findByText('Güncellemeler PlayerActivity.onStop içinde durduruluyor.')).toBeInTheDocument()
    expect(screen.queryByText('👍 Doğru')).not.toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: 'Uyarıyı aç' })[0]).toHaveAttribute('href', '/analyses/a_8f3c/fix/f2')

    await user.click(screen.getByRole('button', { name: 'Tümü' }))
    expect(await screen.findAllByText('👍 Doğru')).toHaveLength(2)
    expect(screen.getByText('Değerlendirmeler')).toBeInTheDocument()
  })

  it('arayüzden yeni admin eklenir; aynı e-posta reddedilir', async () => {
    const user = userEvent.setup()
    renderApp('/users', admin)
    await screen.findByText('test@ornek.edu.tr')
    await user.click(screen.getByRole('button', { name: 'Kullanıcı ekle' }))
    const dialog = screen.getByRole('dialog', { name: 'Kullanıcı ekle' })

    await user.click(within(dialog).getByRole('button', { name: 'Ekle' }))
    expect(within(dialog).getByText('Şifre en az 8 karakter olmalı.')).toBeInTheDocument()

    await user.type(within(dialog).getByLabelText(/^Ad soyad/), 'Zeynep Kaya')
    await user.type(within(dialog).getByLabelText(/^E-posta/), 'zeynep@ornek.edu.tr')
    await user.click(within(dialog).getByRole('button', { name: 'Rastgele üret' }))
    expect((within(dialog).getByLabelText(/^Geçici şifre/) as HTMLInputElement).value).toHaveLength(12)
    await user.selectOptions(within(dialog).getByLabelText('Rol'), 'admin')
    await user.click(within(dialog).getByRole('button', { name: 'Ekle' }))

    expect(await screen.findByText('zeynep@ornek.edu.tr')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    const row = screen.getByText('zeynep@ornek.edu.tr').closest('tr')!
    expect(within(row).getByRole('combobox', { name: 'Zeynep Kaya rolü' })).toHaveValue('admin')

    await user.click(screen.getByRole('button', { name: 'Kullanıcı ekle' }))
    const again = screen.getByRole('dialog', { name: 'Kullanıcı ekle' })
    await user.type(within(again).getByLabelText(/^Ad soyad/), 'Başka')
    await user.type(within(again).getByLabelText(/^E-posta/), 'zeynep@ornek.edu.tr')
    await user.type(within(again).getByLabelText(/^Geçici şifre/), 'gecici-sifre')
    await user.click(within(again).getByRole('button', { name: 'Ekle' }))
    expect(await within(again).findByRole('alert')).toHaveTextContent('Bu e-posta ile kayıtlı bir hesap var.')
  })

  it('kullanıcıyı devre dışı bırakır', async () => {
    const user = userEvent.setup()
    renderApp('/users', admin)
    const row = (await screen.findByText('test@ornek.edu.tr')).closest('tr')!
    await user.click(within(row).getByRole('button', { name: 'Devre dışı bırak' }))
    expect(await within(row).findByText('Pasif')).toBeInTheDocument()
    expect(within(row).getByRole('button', { name: 'Etkinleştir' })).toBeInTheDocument()
  })
})
