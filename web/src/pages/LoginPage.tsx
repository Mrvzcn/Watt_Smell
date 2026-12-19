import { useState, type FormEvent, type ReactNode } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/components/Icon'
import { LogoMark } from '@/components/Logo'
import { SegmentedTabs } from '@/components/ui'
import { Modal } from '@/components/Modal'
import { api } from '@/api'
import { cx } from '@/lib/cx'
import { isEmail } from '@/lib/validation'

type Mode = 'login' | 'register'

/** Koyu paneldeki süzülen parçacıklar (tasarımdaki konumlar) */
const PARTICLES: [left: number, bottom: number, size: number, dur: number, delay: number][] = [
  [49, 12, 3, 11, -3], [36, 8, 3, 9, -8], [37, 7, 2, 11, -9], [40, 35, 4, 14, -2],
  [80, 16, 4, 15, -7], [25, 10, 3, 16, -8], [14, 30, 2, 13, 0], [40, 31, 2, 13, -6],
  [55, 22, 2, 18, -9], [58, 23, 4, 11, -7], [42, 11, 5, 9, -2], [8, 24, 3, 13, -15],
  [92, 16, 2, 11, -6], [11, 21, 3, 12, -14], [38, 6, 5, 14, -13], [78, 15, 5, 17, -6],
]

interface Errors {
  name?: string
  email?: string
  password?: string
  password2?: string
  form?: string
}

export function LoginPage() {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [mode, setMode] = useState<Mode>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [errors, setErrors] = useState<Errors>({})
  const [busy, setBusy] = useState(false)
  const [forgot, setForgot] = useState(false)

  const from = (location.state as { from?: string } | null)?.from ?? '/dashboard'
  if (user && !busy) return <Navigate to={from} replace />

  const isLogin = mode === 'login'

  const validate = (): Errors => {
    const e: Errors = {}
    if (!isLogin && name.trim().length < 2) e.name = 'Adını ve soyadını yaz.'
    if (!isEmail(email)) e.email = 'Geçerli bir e-posta adresi yaz.'
    if (password.length < 8) e.password = 'Şifre en az 8 karakter olmalı.'
    if (!isLogin && password2 !== password) e.password2 = 'Şifreler aynı değil.'
    return e
  }

  const onSubmit = async (ev: FormEvent) => {
    ev.preventDefault()
    const e = validate()
    setErrors(e)
    if (Object.keys(e).length) return
    setBusy(true)
    try {
      if (isLogin) await login(email, password, true) // oturum tarayıcı kapansa da kalır
      else await register(name, email, password)
      navigate(from, { replace: true })
    } catch (err) {
      setErrors({ form: err instanceof Error ? err.message : 'Giriş yapılamadı.' })
      setBusy(false)
    }
  }

  const switchMode = (m: Mode) => {
    setMode(m)
    setErrors({})
  }

  return (
    <div className="flex min-h-screen flex-wrap bg-canvas font-sans text-ink">
      {/* Sol: tanıtım paneli */}
      <section className="bgdark relative box-border flex flex-[1_1_520px] flex-col gap-10 overflow-hidden bg-panel px-6 py-10 text-white sm:px-14 sm:py-12">
        {PARTICLES.map(([left, bottom, size, dur, delay], i) => (
          <span
            key={i}
            aria-hidden="true"
            className="particle"
            style={{ left: `${left}%`, bottom: `${bottom}%`, width: size, height: size, animationDuration: `${dur}s`, animationDelay: `${delay}s` }}
          />
        ))}
        <div className="relative flex items-center gap-2.5">
          <LogoMark size={40} radius={11} icon={22} />
          <span className="font-display text-xl font-bold">WattSmell</span>
        </div>
        <div className="fu relative flex max-w-[520px] flex-col gap-4">
          <h2 className="m-0 font-display text-[clamp(32px,4vw,44px)] leading-[1.08] font-bold tracking-[-0.02em]">
            Pili boşa harcayan kodu, çalıştırmadan bul.
          </h2>
          <p className="m-0 text-base leading-relaxed text-panel-text">
            Android projeni yükle; açık unutulan WakeLock, konum ve sensör kullanımlarını satır satır göster, düzeltmeyi öner ve farkı
            gerçek cihazda ölç.
          </p>
        </div>
        <div
          aria-hidden="true"
          className="fu d2 relative max-w-[520px] overflow-hidden rounded-2xl border border-panel-line bg-panel-2 px-5 py-[18px] font-mono text-[13px] leading-6 text-panel-text"
        >
          <div className="scan absolute inset-x-0 top-[18px] h-6 bg-[linear-gradient(90deg,rgba(184,240,74,0),rgba(184,240,74,.16),rgba(184,240,74,0))]" />
          <div className="relative whitespace-pre">
            <span className="text-faint">41</span>  wakeLock = pm.newWakeLock(PARTIAL, <span className="text-lime">"app:sync"</span>)
          </div>
          <div className="line-glow relative rounded-md whitespace-pre text-white">
            <span className="text-faint">42</span>  wakeLock.acquire()
          </div>
          <div className="relative whitespace-pre">
            <span className="text-faint">43</span>  syncData()
          </div>
          <div className="relative whitespace-pre text-faint">44  // release() çağrılmıyor</div>
          <div className="relative whitespace-pre">
            <span className="text-faint">45</span>  {'}'}
          </div>
          <div className="relative mt-2 flex items-center gap-2 font-sans text-[13px] text-high-glow">
            <Icon name="warning" size={16} strokeWidth={2} />
            Satır 42: WakeLock alınıyor ama bırakılmıyor
          </div>
        </div>
        <div className="fu d3 relative mt-auto flex items-center gap-3.5">
          <div className="relative box-border h-[30px] w-16 rounded-[7px] border-2 border-panel-text p-[3px]">
            <div className="charge h-full rounded-[3px] bg-lime" />
            <span className="absolute top-2 -right-[7px] h-2.5 w-1 rounded-r-sm bg-panel-text" />
          </div>
          <span className="text-sm text-panel-text">Düzelt, ölç, farkı gör.</span>
        </div>
      </section>

      {/* Sağ: form */}
      <section className="bgfx box-border flex flex-[1_1_460px] items-center justify-center px-6 py-12 sm:px-8">
        <div className="fu d1 flex w-full max-w-[420px] flex-col gap-6">
          <div className="flex flex-col gap-2">
            <h1 className="m-0 font-display text-[32px] font-bold tracking-[-0.02em]">{isLogin ? 'Tekrar hoş geldin' : 'Hesap oluştur'}</h1>
            <p className="m-0 text-[15px] text-muted">
              {isLogin ? 'Projelerine ve geçmiş analizlerine ulaşmak için giriş yap.' : 'Birkaç saniyede kaydol, ilk projeni yükle.'}
            </p>
          </div>

          <SegmentedTabs
            label="Giriş veya kayıt"
            size="lg"
            value={mode}
            onChange={switchMode}
            options={[
              { id: 'login', label: 'Giriş yap' },
              { id: 'register', label: 'Kayıt ol' },
            ]}
          />

          <form className="flex flex-col gap-4" onSubmit={onSubmit} noValidate>
            {!isLogin && (
              <Field label="Ad soyad" error={errors.name}>
                <input className="field" type="text" autoComplete="name" placeholder="Adın ve soyadın" value={name} onChange={(e) => setName(e.target.value)} aria-invalid={!!errors.name} />
              </Field>
            )}
            <Field label="E-posta" error={errors.email}>
              <input className="field" type="email" autoComplete="email" placeholder="ornek@universite.edu.tr" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!errors.email} />
            </Field>
            <Field label="Şifre" error={errors.password}>
              <input
                className="field"
                type="password"
                autoComplete={isLogin ? 'current-password' : 'new-password'}
                placeholder="En az 8 karakter"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                aria-invalid={!!errors.password}
              />
            </Field>
            {!isLogin && (
              <Field label="Şifre tekrar" error={errors.password2}>
                <input className="field" type="password" autoComplete="new-password" placeholder="Şifreni tekrar yaz" value={password2} onChange={(e) => setPassword2(e.target.value)} aria-invalid={!!errors.password2} />
              </Field>
            )}
            {isLogin && (
              <div className="flex items-center justify-end text-sm">
                <button type="button" className="border-none bg-transparent p-0 font-semibold text-brand hover:text-brand-hover" onClick={() => setForgot(true)}>
                  Şifremi unuttum
                </button>
              </div>
            )}
            {errors.form && (
              <p role="alert" className="m-0 rounded-[10px] bg-high-bg px-3 py-2.5 text-sm font-medium text-high-text">
                {errors.form}
              </p>
            )}
            <button
              type="submit"
              disabled={busy}
              className={cx(
                'mt-1 flex h-12 items-center justify-center gap-2 rounded-xl border-none text-[15px] font-semibold text-white transition-colors',
                busy ? 'bg-brand-mid' : 'bg-brand hover:bg-brand-hover',
              )}
            >
              {busy && <span className="spinner size-4 rounded-full border-2 border-white/35 border-t-white" />}
              {isLogin ? 'Giriş yap' : 'Kayıt ol'}
              {!busy && <Icon name="arrowRight" size={16} strokeWidth={2.2} />}
            </button>
          </form>

          {forgot && <ForgotPasswordModal initialEmail={email} onClose={() => setForgot(false)} />}

        </div>
      </section>
    </div>
  )
}

function Field({ label, error, children }: { label: string; error?: string; children: ReactNode }) {
  return (
    <label className="flex flex-col gap-1.5 text-[13px] font-semibold">
      {label}
      {children}
      {error && <span className="text-xs font-medium text-high-text">{error}</span>}
    </label>
  )
}

/** "Şifremi unuttum": e-postaya sıfırlama bağlantısı ister. */
function ForgotPasswordModal({ initialEmail, onClose }: { initialEmail: string; onClose: () => void }) {
  const [email, setEmail] = useState(initialEmail)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)

  const submit = async (ev: FormEvent) => {
    ev.preventDefault()
    if (!isEmail(email)) {
      setError('Geçerli bir e-posta adresi yaz.')
      return
    }
    setBusy(true)
    setError('')
    try {
      await api.requestPasswordReset(email)
      setSent(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'İstek gönderilemedi.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal open onClose={onClose} labelledBy="forgot-title">
      <div className="flex items-start justify-between gap-3">
        <div className="flex flex-col gap-1.5">
          <h2 id="forgot-title" className="m-0 font-display text-[22px] font-bold">
            Şifremi unuttum
          </h2>
          <p className="m-0 text-sm text-muted">E-postana şifreni yenilemen için bir bağlantı gönderelim.</p>
        </div>
        <button type="button" aria-label="Kapat" onClick={onClose} className="flex size-9 flex-none items-center justify-center rounded-[10px] border-none bg-divider">
          <Icon name="close" size={16} strokeWidth={2.2} color="#33403A" />
        </button>
      </div>
      {sent ? (
        <div className="flex flex-col gap-4">
          <p role="status" className="m-0 rounded-[10px] bg-brand-soft px-3 py-2.5 text-sm font-medium text-brand-hover">
            Bu e-posta kayıtlıysa sıfırlama bağlantısı gönderdik. Gelen kutunu (ve spam klasörünü) kontrol et. Bağlantı 1 saat geçerli.
          </p>
          <button type="button" onClick={onClose} className="h-12 rounded-xl border-none bg-brand text-[15px] font-semibold text-white hover:bg-brand-hover">
            Tamam
          </button>
        </div>
      ) : (
        <form noValidate onSubmit={submit} className="flex flex-col gap-4">
          <Field label="E-posta" error={error}>
            <input className="field" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!error} />
          </Field>
          <button
            type="submit"
            disabled={busy}
            className={cx('h-12 rounded-xl border-none text-[15px] font-semibold text-white', busy ? 'bg-brand-mid' : 'bg-brand hover:bg-brand-hover')}
          >
            {busy ? 'Gönderiliyor…' : 'Bağlantı gönder'}
          </button>
        </form>
      )}
    </Modal>
  )
}
