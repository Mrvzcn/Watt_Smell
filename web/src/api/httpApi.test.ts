import { afterEach, describe, expect, it, vi } from 'vitest'
import sample from '@docs/sample-result.json'
import type { AnalysisResult } from '@/domain/types'
import { SESSION_EXPIRED_EVENT } from '@/auth/session'
import { createHttpApi } from './httpApi'
import { createMockApi } from './mockApi'
import { ApiError } from './types'

const result = sample as AnalysisResult

/** Sahte fetch: her çağrıyı kaydeder ve verilen cevabı döndürür. */
function fakeFetch(...cevaplar: Response[]) {
  const fn = vi.fn(async () => cevaplar.shift() ?? new Response(null, { status: 500 }))
  vi.stubGlobal('fetch', fn)
  return fn
}
const jsonCevap = (veri: unknown, status = 200) =>
  new Response(JSON.stringify(veri), { status, headers: { 'Content-Type': 'application/json' } })

const api = () => createHttpApi('http://sunucu:8000/', createMockApi())

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('httpApi', () => {
  it('zip yükler, seçilen kokuları gönderir ve adımları sonuna kadar bildirir', async () => {
    const fetch = fakeFetch(jsonCevap({ ...result, analysis_id: 'a_1' }))
    const adimlar: number[] = []
    const file = new File(['PK'], 'uygulama.zip', { type: 'application/zip' })

    const r = await api().startAnalysis({ source: { kind: 'zip', file }, smells: ['wakelock', 'sensor'] }, (i) =>
      adimlar.push(i),
    )

    expect(r).toEqual({ analysisId: 'a_1', findingCount: result.findings.length })
    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('http://sunucu:8000/api/analizler')
    const body = init.body as FormData
    expect((body.get('dosya') as File).name).toBe('uygulama.zip')
    expect(body.getAll('kokular')).toEqual(['wakelock', 'sensor'])
    expect(adimlar[0]).toBe(0)
    expect(adimlar.at(-1)).toBe(5)
  })

  it('GitHub deposunu JSON ile gönderir', async () => {
    const fetch = fakeFetch(jsonCevap({ ...result, analysis_id: 'a_2' }))
    await api().startAnalysis(
      { source: { kind: 'github', url: 'https://github.com/a/b', branch: 'dev' }, smells: ['location'] },
      () => {},
    )
    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('http://sunucu:8000/api/analizler/github')
    expect(JSON.parse(init.body as string)).toEqual({ url: 'https://github.com/a/b', dal: 'dev', kokular: ['location'] })
  })

  it('sunucunun Türkçe hata mesajını gösterir', async () => {
    fakeFetch(jsonCevap({ detail: 'Zip içinde klasör dışına çıkan yol var: ../x.java' }, 400))
    const file = new File(['PK'], 'kotu.zip')
    const hata = await api()
      .startAnalysis({ source: { kind: 'zip', file }, smells: ['wakelock'] }, () => {})
      .catch((e: unknown) => e)
    expect(hata).toBeInstanceOf(ApiError)
    expect((hata as ApiError).message).toContain('klasör dışına')
    expect((hata as ApiError).status).toBe(400)
  })

  it('sunucu kapalıysa anlaşılır hata verir', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))))
    await expect(api().getAnalysis('a_1')).rejects.toThrow('Sunucuya bağlanılamadı')
  })

  it('düzeltilmiş dosyayı adıyla indirir', async () => {
    const fetch = fakeFetch(
      new Response('package x\n', {
        headers: { 'Content-Disposition': "attachment; filename*=UTF-8''KonumTakibi.kt" },
      }),
    )
    const { blob, filename } = await api().downloadFixedFile('a_1', 'f2')
    expect(filename).toBe('KonumTakibi.kt')
    expect(await blob.text()).toBe('package x\n')
    const [url] = fetch.mock.calls[0] as unknown as [string]
    expect(url).toBe('http://sunucu:8000/api/analizler/a_1/uyarilar/f2/duzeltilmis-dosya')
  })

  it('düzelt / geri al ve yok say doğru adreslere gider', async () => {
    const yanit = () => new Response(null, { status: 204 })
    const fetch = fakeFetch(yanit(), yanit(), yanit(), yanit())
    const a = api()
    await a.applyFix('a_1', 'f1')
    await a.undoFix('a_1', 'f1')
    await a.setIgnored('a_1', 'f3', true)
    await a.setIgnored('a_1', 'f3', false)
    const cagrilar = fetch.mock.calls.map((c) => {
      const [url, init] = c as unknown as [string, RequestInit]
      return `${init.method} ${url.replace('http://sunucu:8000', '')}`
    })
    expect(cagrilar).toEqual([
      'POST /api/analizler/a_1/uyarilar/f1/duzeltme',
      'DELETE /api/analizler/a_1/uyarilar/f1/duzeltme',
      'PUT /api/analizler/a_1/uyarilar/f3/yok-say',
      'DELETE /api/analizler/a_1/uyarilar/f3/yok-say',
    ])
  })

  it('sunucusu olmayan ekranlar örnek veriyle çalışmaya devam eder', async () => {
    const fetch = fakeFetch()
    const olcumler = await api().getMeasurements()
    expect(olcumler.results.length).toBeGreaterThan(0)
    expect(fetch).not.toHaveBeenCalled()
  })

  const ozet = {
    id: 'a_2',
    proje: 'uygulama',
    sira: 2,
    kaynak_turu: 'github',
    kaynak: 'github.com/ornek/uygulama · main',
    tarih: '2026-12-18T21:00:00Z',
    uyari_sayisi: 3,
    duzeltilen: 1,
  }

  it('Dashboard verisini sunucunun panosundan üretir', async () => {
    const fetch = fakeFetch(
      jsonCevap({
        proje_sayisi: 2,
        bu_ay_proje: 1,
        analiz_sayisi: 5,
        bu_ay_analiz: 4,
        koku_sayisi: 3,
        duzeltilen: 1,
        dagilim: { wakelock: 2, location: 0, sensor: 1 },
        son_analizler: [ozet],
        dogruluk: 0.75,
        geri_bildirim_sayisi: 8,
      }),
    )
    const pano = await api().getDashboard()
    expect((fetch.mock.calls[0] as unknown as [string])[0]).toBe('http://sunucu:8000/api/pano')
    expect(pano.stats).toEqual({
      projects: 2,
      projectsThisMonth: 1,
      analyses: 5,
      analysesThisMonth: 4,
      smells: 3,
      smellsFixed: 1,
      accuracy: 0.75,
      feedbackCount: 8,
    })
    expect(pano.distribution).toContainEqual({ smell: 'sensor', count: 1 })
    expect(pano.recent[0]).toEqual({
      id: 'a_2',
      projectName: 'uygulama',
      source: 'github',
      sourceLabel: 'github.com/ornek/uygulama · main',
      version: '2',
      createdAt: '2026-12-18T21:00:00Z',
      smellCount: 3,
      fixedCount: 1,
      status: 'done',
    })
  })

  it('projeleri ve geçmişi sunucudan alır; yüklemeler "zip" olarak görünür', async () => {
    const proje = {
      id: 4,
      ad: 'uygulama',
      kaynak_turu: 'yukleme',
      kaynak: 'uygulama.zip',
      diller: ['Kotlin'],
      analiz_sayisi: 2,
      acik_koku: 1,
      son_analiz_tarihi: '2026-12-18T21:00:00Z',
      son_analiz_id: 'a_2',
    }
    const fetch = fakeFetch(jsonCevap([proje]), jsonCevap([proje]), jsonCevap([ozet]))
    const a = api()
    expect(await a.listProjects()).toEqual([
      {
        id: '4',
        name: 'uygulama',
        source: 'uygulama.zip',
        kind: 'zip',
        languages: ['Kotlin'],
        analysisCount: 2,
        openSmells: 1,
        status: 'done',
        lastAnalysisAt: '2026-12-18T21:00:00Z',
        latestAnalysisId: 'a_2',
      },
    ])
    expect(await a.listHistoryProjects()).toEqual(['uygulama'])
    expect((await a.getHistory('uygulama & co'))[0].version).toBe('2')
    expect((fetch.mock.calls[2] as unknown as [string])[0]).toBe('http://sunucu:8000/api/analizler?proje=uygulama%20%26%20co')
  })

  it('sunucuya bağlıyken "Örnek veri" rozeti gösterilmez', () => {
    expect(api().isSample).toBe(false)
  })

  it('giriş yapar ve sunucunun kullanıcı bilgisini arayüzün biçimine çevirir', async () => {
    const fetch = fakeFetch(
      jsonCevap({ token: 'jwt-1', kullanici: { id: 7, ad: 'Ayşe', eposta: 'ayse@ornek.com', rol: 'admin' } }),
    )
    const oturum = await api().login(' ayse@ornek.com ', 'gizli-sifre')
    expect(oturum).toEqual({ token: 'jwt-1', user: { id: '7', name: 'Ayşe', email: 'ayse@ornek.com', role: 'admin' } })
    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('http://sunucu:8000/api/hesap/giris')
    expect(JSON.parse(init.body as string)).toEqual({ eposta: 'ayse@ornek.com', sifre: 'gizli-sifre' })
  })

  it('kayıt olurken sunucunun hata mesajını gösterir', async () => {
    fakeFetch(jsonCevap({ detail: 'Bu e-posta ile kayıtlı bir hesap var.' }, 409))
    await expect(api().register('Ayşe', 'ayse@ornek.com', 'gizli-sifre')).rejects.toThrow('Bu e-posta ile kayıtlı bir hesap var.')
  })

  it('doğrulama hatasını (422) anlaşılır bir mesaja çevirir', async () => {
    fakeFetch(jsonCevap({ detail: [{ loc: ['body', 'eposta'], msg: 'value is not a valid email address' }] }, 422))
    await expect(api().login('yanlis', 'gizli-sifre')).rejects.toThrow('Geçerli bir e-posta adresi yaz.')
  })

  it('token varsa her isteğe Authorization başlığı ekler', async () => {
    const fetch = fakeFetch(jsonCevap({ analysis_id: null }))
    await createHttpApi('http://sunucu:8000', createMockApi(), () => 'jwt-1').latestAnalysisId()
    const [, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(new Headers(init.headers).get('Authorization')).toBe('Bearer jwt-1')
  })

  it('sunucu oturumu reddederse (401) oturum bitti olayını yayınlar', async () => {
    fakeFetch(jsonCevap({ detail: 'Oturumunuzun süresi doldu, tekrar giriş yapın.' }, 401))
    const dinleyici = vi.fn()
    window.addEventListener(SESSION_EXPIRED_EVENT, dinleyici)
    const a = createHttpApi('http://sunucu:8000', createMockApi(), () => 'eski-token')
    await expect(a.getAnalysis('a_1')).rejects.toBeInstanceOf(ApiError)
    window.removeEventListener(SESSION_EXPIRED_EVENT, dinleyici)
    expect(dinleyici).toHaveBeenCalledOnce()
  })

  it('yanlış şifre (401, token yokken) oturum bitti olayı yayınlamaz', async () => {
    fakeFetch(jsonCevap({ detail: 'E-posta ya da şifre yanlış.' }, 401))
    const dinleyici = vi.fn()
    window.addEventListener(SESSION_EXPIRED_EVENT, dinleyici)
    await expect(api().login('ayse@ornek.com', 'yanlis-sifre')).rejects.toThrow('E-posta ya da şifre yanlış.')
    window.removeEventListener(SESSION_EXPIRED_EVENT, dinleyici)
    expect(dinleyici).not.toHaveBeenCalled()
  })

  it('oyları ve puanı doğru adreslere gönderir, geri yükler', async () => {
    const bos = () => new Response(null, { status: 204 })
    const fetch = fakeFetch(bos(), bos(), bos(), jsonCevap({ oylar: { f1: 'up' }, puan: { yildiz: 4, yorum: 'iyi' } }))
    const a = api()
    await a.sendFeedback('a_1', 'f1', 'up')
    await a.sendFeedback('a_1', 'f1', null)
    await a.rateAnalysis('a_1', 4, 'iyi')
    expect(await a.getFeedback('a_1')).toEqual({ votes: { f1: 'up' }, reasons: {}, rating: { stars: 4, comment: 'iyi' } })

    const cagrilar = fetch.mock.calls.map((c) => {
      const [url, init] = c as unknown as [string, RequestInit]
      return [`${init.method ?? 'GET'} ${url.replace('http://sunucu:8000', '')}`, init.body ?? null]
    })
    expect(cagrilar).toEqual([
      ['PUT /api/analizler/a_1/uyarilar/f1/geri-bildirim', JSON.stringify({ oy: 'up' })],
      ['DELETE /api/analizler/a_1/uyarilar/f1/geri-bildirim', null],
      ['PUT /api/analizler/a_1/puan', JSON.stringify({ yildiz: 4, yorum: 'iyi' })],
      ['GET /api/analizler/a_1/geri-bildirim', null],
    ])
  })

  it('henüz puan verilmemişse rating null döner', async () => {
    fakeFetch(jsonCevap({ oylar: {}, nedenler: {}, puan: null }))
    expect(await api().getFeedback('a_1')).toEqual({ votes: {}, reasons: {}, rating: null })
  })

  it('yanlış oyunda nedeni ve açıklamayı gönderir, geri yükler', async () => {
    const fetch = fakeFetch(
      new Response(null, { status: 204 }),
      jsonCevap({ oylar: { f2: 'down' }, nedenler: { f2: { neden: 'bilincli', aciklama: 'navigasyon' } }, puan: null }),
    )
    const a = api()
    await a.sendFeedback('a_1', 'f2', 'down', { reason: 'bilincli', note: 'navigasyon' })
    const [, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(init.method).toBe('PUT')
    expect(init.body).toBe(JSON.stringify({ oy: 'down', neden: 'bilincli', aciklama: 'navigasyon' }))
    expect(await a.getFeedback('a_1')).toEqual({
      votes: { f2: 'down' },
      reasons: { f2: { reason: 'bilincli', note: 'navigasyon' } },
      rating: null,
    })
  })

  it('admin uç noktalarını çağırır ve alanları çevirir', async () => {
    const fetch = fakeFetch(
      jsonCevap({
        kullanici_sayisi: 3, analiz_sayisi: 5, yanlis_alarm_orani: 0.25, memnuniyet: null, puan_sayisi: 0,
        kural_isabeti: [{ koku: 'wakelock', dogruluk: 0.75, oy_sayisi: 4, nedenler: { baska_yerde: 1, bilincli: 0, yanlis_okuma: 0, diger: 0, belirtilmedi: 0 } }],
      }),
      jsonCevap([{ analiz_id: 'a_1', uyari_id: 'f2', tarih: '2026-12-18T10:00:00Z', kullanici: 'Ayşe', eposta: 'a@o.com', proje: 'P',
        koku: 'location', kural: 'LOC001', dosya: 'a/B.kt', satir: 7, oy: 'down', neden: null, aciklama: '' }]),
      jsonCevap({ id: 7, ad: 'Ali', eposta: 'ali@o.com', rol: 'admin', aktif: false, proje_sayisi: 1, analiz_sayisi: 2,
        olusturulma: '2026-12-01T10:00:00Z', son_giris: null }),
    )
    const a = api()
    const o = await a.getAdminOverview()
    expect(o.stats).toEqual({ users: 3, analyses: 5, falsePositiveRate: 0.25, satisfaction: null, ratingCount: 0 })
    expect(o.ruleAccuracy[0]).toMatchObject({ smell: 'wakelock', accuracy: 0.75, votes: 4 })

    const [g] = await a.listAdminFeedback({ vote: 'down', smell: 'location' })
    expect(g).toMatchObject({ analysisId: 'a_1', findingId: 'f2', file: 'a/B.kt', line: 7, reason: null, userName: 'Ayşe' })

    const u = await a.updateUser('7', { role: 'admin', active: false })
    expect(u).toMatchObject({ id: '7', role: 'admin', active: false, lastLogin: null, analysisCount: 2 })

    const cagrilar = fetch.mock.calls.map((c) => {
      const [url, init] = c as unknown as [string, RequestInit]
      return [`${init?.method ?? 'GET'} ${url.replace('http://sunucu:8000', '')}`, init?.body ?? null]
    })
    expect(cagrilar).toEqual([
      ['GET /api/admin/ozet', null],
      ['GET /api/admin/geri-bildirimler?koku=location&oy=down', null],
      ['PATCH /api/admin/kullanicilar/7', JSON.stringify({ rol: 'admin', aktif: false })],
    ])
  })

  it('admin yeni kullanıcı oluşturur', async () => {
    const fetch = fakeFetch(
      jsonCevap({ id: 9, ad: 'Zeynep', eposta: 'zeynep@o.com', rol: 'admin', aktif: true, proje_sayisi: 0, analiz_sayisi: 0,
        olusturulma: '2026-12-19T10:00:00Z', son_giris: null }, 201),
    )
    const u = await api().createUser({ name: ' Zeynep ', email: 'zeynep@o.com', password: 'gecici-sifre', role: 'admin' })
    expect(u).toMatchObject({ id: '9', role: 'admin', lastLogin: null })
    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(`${init.method} ${url}`).toBe('POST http://sunucu:8000/api/admin/kullanicilar')
    expect(init.body).toBe(JSON.stringify({ ad: 'Zeynep', eposta: 'zeynep@o.com', sifre: 'gecici-sifre', rol: 'admin' }))
  })

  it('PDF raporlarını doğru adreslerden indirir', async () => {
    const pdf = () =>
      new Response('%PDF-1.4', {
        headers: { 'Content-Type': 'application/pdf', 'Content-Disposition': "attachment; filename*=UTF-8''wattsmell-hava-durumu-rapor.pdf" },
      })
    const fetch = fakeFetch(pdf(), pdf())
    const a = api()
    expect((await a.downloadAnalysisReport('a_1')).filename).toBe('wattsmell-hava-durumu-rapor.pdf')
    const r = await a.downloadProjectReport('hava durumu', false)
    expect(r.blob.size).toBeGreaterThan(0)
    const urls = fetch.mock.calls.map((c) => (c as unknown as [string])[0].replace('http://sunucu:8000', ''))
    expect(urls).toEqual(['/api/analizler/a_1/rapor?kod=true', '/api/projeler/rapor?proje=hava%20durumu&kod=false'])
  })

  it('şifre sıfırlama isteklerini gönderir', async () => {
    const bos = () => new Response(null, { status: 204 })
    const fetch = fakeFetch(bos(), bos())
    const a = api()
    await a.requestPasswordReset(' ali@ornek.com ')
    await a.resetPassword('tok123', 'yeni-sifre-1')
    const cagrilar = fetch.mock.calls.map((c) => {
      const [url, init] = c as unknown as [string, RequestInit]
      return [url.replace('http://sunucu:8000', ''), init.body]
    })
    expect(cagrilar).toEqual([
      ['/api/hesap/sifre-unuttum', JSON.stringify({ eposta: 'ali@ornek.com' })],
      ['/api/hesap/sifre-sifirla', JSON.stringify({ token: 'tok123', sifre: 'yeni-sifre-1' })],
    ])
  })
})
