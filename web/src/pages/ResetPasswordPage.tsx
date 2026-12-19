import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from '@/api'
import { LogoMark } from '@/components/Logo'
import { cx } from '@/lib/cx'

/** E-postadaki bağlantıyla açılan "yeni şifre" sayfası: /reset-password?token=... */
export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [errors, setErrors] = useState<{ password?: string; password2?: string; form?: string }>({})
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)

  const submit = async (ev: FormEvent) => {
    ev.preventDefault()
    const e: typeof errors = {}
    if (password.length < 8) e.password = 'Şifre en az 8 karakter olmalı.'
    if (password2 !== password) e.password2 = 'Şifreler aynı değil.'
    setErrors(e)
    if (Object.keys(e).length) return
    setBusy(true)
    try {
      await api.resetPassword(token, password)
      setDone(true)
    } catch (err) {
      setErrors({ form: err instanceof Error ? err.message : 'Şifre değiştirilemedi.' })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="bgfx flex min-h-screen items-center justify-center bg-canvas px-6 py-12 font-sans text-ink">
      <div className="fu flex w-full max-w-[420px] flex-col gap-6">
        <div className="flex items-center gap-2.5">
          <LogoMark size={36} radius={10} icon={20} />
          <span className="font-display text-lg font-bold">WattSmell</span>
        </div>
        <div className="flex flex-col gap-2">
          <h1 className="m-0 font-display text-[30px] font-bold tracking-[-0.02em]">Yeni şifre belirle</h1>
          <p className="m-0 text-[15px] text-muted">Hesabın için yeni bir şifre yaz.</p>
        </div>

        {!token ? (
          <p role="alert" className="m-0 rounded-[10px] bg-high-bg px-3 py-2.5 text-sm font-medium text-high-text">
            Bağlantı eksik. E-postadaki bağlantıyı tam olarak açtığından emin ol ya da yeniden şifre sıfırlama iste.
          </p>
        ) : done ? (
          <p role="status" className="m-0 rounded-[10px] bg-brand-soft px-3 py-2.5 text-sm font-medium text-brand-hover">
            Şifren değiştirildi. Artık yeni şifrenle giriş yapabilirsin.
          </p>
        ) : (
          <form noValidate onSubmit={submit} className="flex flex-col gap-4">
            <Field label="Yeni şifre" error={errors.password}>
              <input className="field" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} aria-invalid={!!errors.password} />
            </Field>
            <Field label="Yeni şifre tekrar" error={errors.password2}>
              <input className="field" type="password" autoComplete="new-password" value={password2} onChange={(e) => setPassword2(e.target.value)} aria-invalid={!!errors.password2} />
            </Field>
            {errors.form && (
              <p role="alert" className="m-0 rounded-[10px] bg-high-bg px-3 py-2.5 text-sm font-medium text-high-text">
                {errors.form}
              </p>
            )}
            <button
              type="submit"
              disabled={busy}
              className={cx('h-12 rounded-xl border-none text-[15px] font-semibold text-white', busy ? 'bg-brand-mid' : 'bg-brand hover:bg-brand-hover')}
            >
              {busy ? 'Kaydediliyor…' : 'Şifreyi değiştir'}
            </button>
          </form>
        )}

        <Link to="/login" className="text-sm font-semibold text-brand">
          Giriş sayfasına dön
        </Link>
      </div>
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
