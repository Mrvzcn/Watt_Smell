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
      accuracy: null,
      feedbackCount: 0,
    })
    expect(pano.distribution).toContainEqual({ smell: 'sensor', count: 1 })
    expect(pano.recent[0]).toEqual({
      id: 'a_2',
      projectName: 'uygulama',
      source: 'github',
      sourceLabel: 'github.com/ornek/uygulama · main',
      version: '#2',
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
    expect((await a.getHistory('uygulama & co'))[0].version).toBe('#2')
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
})
