import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { api } from '@/api'
import { useAuth } from '@/auth/AuthContext'
import { Icon } from '@/components/Icon'
import { Modal } from '@/components/Modal'
import { useToast } from '@/components/Toast'
import { Button, Card, CardTitle, ErrorState, LoadingState, PageHeader, Pill } from '@/components/ui'
import type { NewUserInput } from '@/api/types'
import type { AdminUser, Role } from '@/domain/types'
import { useAsync } from '@/hooks/useAsync'
import { cx } from '@/lib/cx'
import { formatDate, formatDateTime, initials } from '@/lib/format'

/** Kullanıcılar (yalnızca admin): liste, yeni hesap / admin ekleme, rol değiştirme, hesabı devre dışı bırakma */
export function AdminUsersPage() {
  const notify = useToast()
  const { user: me } = useAuth()
  const usersQ = useAsync(() => api.listUsers(), [])
  // Sunucudan dönen güncel hâller (liste yeniden yüklenmeden ekranda görünsün)
  const [changed, setChanged] = useState<Record<string, AdminUser>>({})
  const [busy, setBusy] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  // Bu sayfada eklenenler (liste yeniden yüklenmeden görünsün)
  const [added, setAdded] = useState<AdminUser[]>([])
  const [adding, setAdding] = useState(false)
  const users = useMemo(() => [...(usersQ.data ?? []), ...added].map((u) => changed[u.id] ?? u), [usersQ.data, added, changed])

  const closeAdd = useCallback(() => setAdding(false), [])
  const createUser = useCallback(
    async (input: NewUserInput) => {
      const created = await api.createUser(input)
      setAdded((a) => [...a, created])
      setAdding(false)
      notify(`${created.name} eklendi${created.role === 'admin' ? ' (Admin)' : ''}. Geçici şifreyi kendisine ilet.`)
    },
    [notify],
  )

  const filtered = useMemo(() => {
    const q = query.trim().toLocaleLowerCase('tr-TR')
    return q ? users.filter((u) => `${u.name} ${u.email}`.toLocaleLowerCase('tr-TR').includes(q)) : users
  }, [users, query])

  const update = async (u: AdminUser, change: { role?: Role; active?: boolean }, done: string) => {
    setBusy(u.id)
    try {
      const updated = await api.updateUser(u.id, change)
      setChanged((c) => ({ ...c, [u.id]: updated }))
      notify(done)
    } catch (e) {
      notify(e instanceof Error ? e.message : 'Kullanıcı güncellenemedi.')
    } finally {
      setBusy(null)
    }
  }

  const header = (
    <>
      <PageHeader
        title="Kullanıcılar"
        description="Hesaplar, roller ve hesap durumu."
        actions={
          <Button onClick={() => setAdding(true)}>
            <Icon name="plus" size={16} strokeWidth={2.2} />
            Kullanıcı ekle
          </Button>
        }
      />
      {adding && <AddUserModal onClose={closeAdd} onSubmit={createUser} />}
    </>
  )
  if (usersQ.error)
    return (
      <>
        {header}
        <ErrorState error={usersQ.error} onRetry={usersQ.reload} />
      </>
    )
  if (usersQ.loading && !usersQ.data)
    return (
      <>
        {header}
        <LoadingState />
      </>
    )

  return (
    <>
      {header}
      <Card className="px-2 pt-2 pb-1">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 pt-4 pb-2">
          <div className="flex flex-col gap-1">
            <CardTitle>Kullanıcılar ve roller</CardTitle>
            <span className="text-[13px] text-muted">Devre dışı bırakılan hesap giriş yapamaz; verileri silinmez.</span>
          </div>
          <label className="flex h-[38px] items-center gap-2 rounded-[10px] border border-field px-3 focus-within:border-brand">
            <Icon name="search" size={14} strokeWidth={2} color="#5B6660" />
            <span className="sr-only">Kullanıcı ara</span>
            <input type="search" placeholder="Kullanıcı ara" value={query} onChange={(e) => setQuery(e.target.value)} className="w-[180px] border-none bg-transparent text-[13px] outline-none" />
          </label>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table compact min-w-[860px]">
            <thead>
              <tr>
                <th scope="col" className="w-[28%]">Kullanıcı</th>
                <th scope="col" className="w-[14%]">Rol</th>
                <th scope="col" className="w-[9%]">Proje</th>
                <th scope="col" className="w-[9%]">Analiz</th>
                <th scope="col" className="w-[16%]">Son giriş</th>
                <th scope="col" className="w-[10%]">Durum</th>
                <th scope="col" className="w-[14%]">İşlem</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((u) => {
                const isMe = me?.id === u.id || me?.email.toLowerCase() === u.email.toLowerCase()
                const locked = isMe || busy === u.id
                return (
                  <tr key={u.id} className={cx(!u.active && 'opacity-70')}>
                    <th scope="row">
                      <span className="flex items-center gap-2.5">
                        <span
                          className={cx(
                            'flex size-[34px] items-center justify-center rounded-full text-[13px] font-bold',
                            u.role === 'admin' ? 'bg-brand-soft text-brand-hover' : 'bg-divider text-mid',
                          )}
                        >
                          {avatarText(u)}
                        </span>
                        <span className="flex flex-col">
                          <span className="text-sm font-semibold text-ink">
                            {u.name}
                            {isMe && <span className="font-normal text-muted"> (sen)</span>}
                          </span>
                          <span className="text-xs font-normal text-muted">{u.email}</span>
                        </span>
                      </span>
                    </th>
                    <td>
                      <select
                        aria-label={`${u.name} rolü`}
                        value={u.role}
                        disabled={locked}
                        title={isMe ? 'Kendi rolünü değiştiremezsin' : undefined}
                        onChange={(e) => {
                          const role = e.target.value as Role
                          void update(u, { role }, `${u.name} artık ${role === 'admin' ? 'Admin' : 'Kullanıcı'}.`)
                        }}
                        className="h-9 rounded-[10px] border border-field bg-white px-2.5 text-[13px] text-ink disabled:opacity-60"
                      >
                        <option value="admin">Admin</option>
                        <option value="user">Kullanıcı</option>
                      </select>
                    </td>
                    <td>{u.projectCount}</td>
                    <td>{u.analysisCount}</td>
                    <td className="text-mid" title={`Kayıt: ${formatDate(u.createdAt)}`}>
                      {u.lastLogin ? formatDateTime(u.lastLogin) : <span className="text-faint">Hiç girmedi</span>}
                    </td>
                    <td>{u.active ? <Pill tone="success">Aktif</Pill> : <Pill tone="neutral">Pasif</Pill>}</td>
                    <td>
                      <button
                        type="button"
                        disabled={locked}
                        title={isMe ? 'Kendi hesabını devre dışı bırakamazsın' : undefined}
                        onClick={() =>
                          void update(u, { active: !u.active }, u.active ? `${u.name} devre dışı bırakıldı.` : `${u.name} yeniden etkin.`)
                        }
                        className={cx(
                          'h-9 rounded-[10px] border bg-white px-3 text-[13px] font-semibold whitespace-nowrap disabled:opacity-50',
                          u.active ? 'border-high-bg text-high-strong hover:border-high-strong' : 'border-field text-mid hover:border-line-strong',
                        )}
                      >
                        {u.active ? 'Devre dışı bırak' : 'Etkinleştir'}
                      </button>
                    </td>
                  </tr>
                )
              })}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={7} className="text-muted">
                    Eşleşen kullanıcı yok.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  )
}

/** "Kullanıcı ekle" penceresi: ad, e-posta, geçici şifre ve rol. Yalnızca açıkken bağlanır. */
function AddUserModal({ onClose, onSubmit }: { onClose: () => void; onSubmit: (input: NewUserInput) => Promise<void> }) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('user')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [touched, setTouched] = useState(false)

  const errors = {
    name: name.trim().length < 2 ? 'Ad en az 2 karakter olmalı.' : undefined,
    email: /^\S+@\S+\.\S+$/.test(email.trim()) ? undefined : 'Geçerli bir e-posta yaz.',
    password: password.length < 8 ? 'Şifre en az 8 karakter olmalı.' : undefined,
  }
  const valid = !errors.name && !errors.email && !errors.password

  const submit = async () => {
    setTouched(true)
    if (!valid || busy) return
    setBusy(true)
    setError('')
    try {
      await onSubmit({ name, email, password, role })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Kullanıcı eklenemedi.')
      setBusy(false)
    }
  }

  return (
    <Modal open onClose={onClose} labelledBy="add-user-title">
      <form
        className="flex flex-col gap-4"
        noValidate
        onSubmit={(e) => {
          e.preventDefault()
          void submit()
        }}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex flex-col gap-1.5">
            <h2 id="add-user-title" className="m-0 font-display text-[22px] font-bold">
              Kullanıcı ekle
            </h2>
            <p className="m-0 text-sm text-muted">Hesap hemen açılır. Geçici şifreyi kişiye sen iletirsin.</p>
          </div>
          <button type="button" aria-label="Kapat" onClick={onClose} className="flex size-9 flex-none items-center justify-center rounded-[10px] border-none bg-divider">
            <Icon name="close" size={16} strokeWidth={2.2} color="#33403A" />
          </button>
        </div>
        <Field label="Ad soyad" error={touched ? errors.name : undefined}>
          <input className="field" type="text" value={name} onChange={(e) => setName(e.target.value)} aria-invalid={touched && !!errors.name} />
        </Field>
        <Field label="E-posta" error={touched ? errors.email : undefined}>
          <input className="field" type="email" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={touched && !!errors.email} />
        </Field>
        <Field label="Geçici şifre" error={touched ? errors.password : undefined}>
          <span className="flex gap-2">
            <input
              className="field flex-1"
              type="text"
              autoComplete="off"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              aria-invalid={touched && !!errors.password}
            />
            <button
              type="button"
              onClick={() => setPassword(randomPassword())}
              className="h-11 flex-none rounded-xl border border-field bg-white px-3 text-[13px] font-semibold text-mid hover:border-line-strong"
            >
              Rastgele üret
            </button>
          </span>
        </Field>
        <Field label="Rol">
          <select value={role} onChange={(e) => setRole(e.target.value as Role)} className="h-11 rounded-xl border border-field bg-white px-3 text-sm font-normal text-ink">
            <option value="user">Kullanıcı</option>
            <option value="admin">Admin</option>
          </select>
        </Field>
        {error && (
          <p role="alert" className="m-0 text-sm font-semibold text-high-strong">
            {error}
          </p>
        )}
        <Button type="submit" disabled={busy}>
          {busy ? 'Ekleniyor…' : 'Ekle'}
        </Button>
      </form>
    </Modal>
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

/** Karışması kolay harfler (0/O, 1/l/I) olmadan 12 karakterlik geçici şifre */
function randomPassword(): string {
  const chars = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
  const bytes = crypto.getRandomValues(new Uint8Array(12))
  return Array.from(bytes, (b) => chars[b % chars.length]).join('')
}

/** "[Ekip üyesi 1]" gibi yer tutucularda K1, diğerlerinde baş harf */
function avatarText(u: AdminUser): string {
  const m = u.name.match(/üyesi (\d+)/)
  return m ? `K${m[1]}` : initials(u.name)
}
