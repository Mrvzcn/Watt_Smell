import type { ComponentPropsWithoutRef, ReactNode } from 'react'
import { Link, type LinkProps } from 'react-router'
import { cx } from '@/lib/cx'

/* ---------- Düğmeler ---------- */

type Variant = 'primary' | 'dark' | 'outline'

const variants: Record<Variant, string> = {
  primary: 'bg-brand text-white hover:bg-brand-hover hover:text-white',
  dark: 'bg-panel text-white hover:bg-[#1b2b22] hover:text-white',
  outline: 'border border-field bg-white text-ink hover:border-line-strong hover:text-ink',
}

const base =
  'inline-flex items-center justify-center gap-2 rounded-xl font-semibold no-underline transition-colors disabled:cursor-not-allowed disabled:opacity-70'

const sizes = {
  md: 'h-11 px-[18px] text-sm',
  lg: 'h-[46px] px-4 text-sm',
  xl: 'h-12 px-5 text-[15px]',
}

interface StyleProps {
  variant?: Variant
  size?: keyof typeof sizes
}

export function Button({ variant = 'primary', size = 'md', className, type = 'button', ...rest }: StyleProps & ComponentPropsWithoutRef<'button'>) {
  return <button type={type} className={cx(base, variants[variant], sizes[size], className)} {...rest} />
}

export function ButtonLink({ variant = 'primary', size = 'md', className, ...rest }: StyleProps & LinkProps) {
  return <Link className={cx(base, variants[variant], sizes[size], className)} {...rest} />
}

/* ---------- Kartlar ve başlıklar ---------- */

export function Card({ className, ...rest }: ComponentPropsWithoutRef<'section'>) {
  return <section className={cx('rounded-2xl border border-line bg-card', className)} {...rest} />
}

export function CardTitle({ children, className }: { children: ReactNode; className?: string }) {
  return <h2 className={cx('m-0 text-[17px] font-semibold', className)}>{children}</h2>
}

export function CardHeader({ title, action, className }: { title: ReactNode; action?: ReactNode; className?: string }) {
  return (
    <div className={cx('flex flex-wrap items-center justify-between gap-3', className)}>
      {typeof title === 'string' ? <CardTitle>{title}</CardTitle> : title}
      {action}
    </div>
  )
}

export function TextLink({ className, ...rest }: LinkProps) {
  return <Link className={cx('text-[13px] font-semibold', className)} {...rest} />
}

interface PageHeaderProps {
  title: string
  description?: ReactNode
  breadcrumb?: ReactNode
  eyebrow?: ReactNode
  actions?: ReactNode
}

export function PageHeader({ title, description, breadcrumb, eyebrow, actions }: PageHeaderProps) {
  return (
    <div className="fu flex flex-wrap items-end justify-between gap-4">
      <div className="flex flex-col gap-1.5">
        {eyebrow}
        {breadcrumb && <span className="text-[13px] text-muted">{breadcrumb}</span>}
        <h1 className="m-0 font-display text-[34px] leading-tight font-bold tracking-[-0.02em]">{title}</h1>
        {description && <p className="m-0 text-[15px] text-muted">{description}</p>}
      </div>
      {actions}
    </div>
  )
}

/* ---------- Rozetler ---------- */

type Tone = 'success' | 'warning' | 'danger' | 'neutral'

const tones: Record<Tone, string> = {
  success: 'bg-brand-soft text-brand-hover',
  warning: 'bg-med-bg text-med-text',
  danger: 'bg-high-bg text-high-text',
  neutral: 'bg-divider text-muted',
}

/** Yuvarlak durum rozeti (Tamamlandı, Analizde, Aktif…) */
export function Pill({ tone, children, pulse }: { tone: Tone; children: ReactNode; pulse?: boolean }) {
  return (
    <span className={cx('inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold whitespace-nowrap', tones[tone])}>
      {pulse && <span className="pulse-dot size-[7px] rounded-full bg-med-dot" />}
      {children}
    </span>
  )
}

/** Köşeli küçük etiket (koku türü, önem derecesi, dil) */
export function Tag({ tone = 'neutral', children, className }: { tone?: Tone | 'plain'; children: ReactNode; className?: string }) {
  const toneClass = tone === 'plain' ? 'bg-divider text-mid font-medium' : tones[tone]
  return <span className={cx('rounded-md px-2 py-[3px] text-xs font-semibold', toneClass, className)}>{children}</span>
}

/** "Örnek veri" uyarısı */
export function SampleBadge({ children = 'Örnek veri' }: { children?: ReactNode }) {
  return <span className="rounded-lg bg-med-bg px-2.5 py-1.5 text-xs font-semibold text-med-text">{children}</span>
}

/* ---------- Sekmeler ve filtreler ---------- */

interface Option<T extends string> {
  id: T
  label: ReactNode
}

/** Beyaz "kaydırak" sekmeler (Giriş/Kayıt, Zip/GitHub, koku seçimi) */
export function SegmentedTabs<T extends string>({
  options,
  value,
  onChange,
  label,
  size = 'md',
  tone = 'tab',
  className,
}: {
  options: Option<T>[]
  value: T
  onChange: (v: T) => void
  label: string
  size?: 'sm' | 'md' | 'lg'
  tone?: 'tab' | 'divider'
  className?: string
}) {
  const h = { sm: 'h-8 px-3 text-[13px] rounded-lg', md: 'h-[38px] px-4 text-sm rounded-[9px]', lg: 'h-10 px-4 text-sm rounded-[9px]' }[size]
  return (
    <div
      role="tablist"
      aria-label={label}
      className={cx('flex', size === 'sm' ? 'rounded-[10px] p-[3px]' : 'rounded-xl p-1', tone === 'tab' ? 'bg-tab' : 'bg-divider', className)}
    >
      {options.map((o) => {
        const on = o.id === value
        return (
          <button
            key={o.id}
            type="button"
            role="tab"
            aria-selected={on}
            onClick={() => onChange(o.id)}
            className={cx(
              'flex-1 border-none font-semibold whitespace-nowrap transition-all duration-200',
              h,
              on ? 'bg-white text-ink shadow-[0_1px_3px_rgba(15,26,20,.12)]' : 'bg-transparent text-muted hover:text-ink',
            )}
          >
            {o.label}
          </button>
        )
      })}
    </div>
  )
}

/** Koyu seçili filtre düğmeleri (Tümü / GitHub / Zip) */
export function FilterPills<T extends string>({
  options,
  value,
  onChange,
  label,
}: {
  options: (Option<T> & { count?: number })[]
  value: T
  onChange: (v: T) => void
  label: string
}) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap items-center gap-2">
      {options.map((o) => {
        const on = o.id === value
        return (
          <button
            key={o.id}
            type="button"
            aria-pressed={on}
            onClick={() => onChange(o.id)}
            className={cx(
              'flex h-9 items-center gap-2 rounded-[10px] border text-[13px] font-semibold transition-all duration-200',
              o.count === undefined ? 'px-3.5' : 'px-3',
              on ? 'border-panel bg-panel text-white' : 'border-line bg-white text-mid hover:border-line-strong',
            )}
          >
            {o.label}
            {o.count !== undefined && (
              <span className={cx('rounded-full px-[7px] py-px text-[11px]', on ? 'bg-lime text-ink' : 'bg-divider text-mid')}>{o.count}</span>
            )}
          </button>
        )
      })}
    </div>
  )
}

/* ---------- Grafik parçaları ---------- */

/** Yatay ilerleme çubuğu, soldan dolar */
export function BarRow({ label, value, ratio, color, height = 12 }: { label: ReactNode; value: ReactNode; ratio: number; color: string; height?: number }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex justify-between text-sm">
        <span className="font-medium">{label}</span>
        <span className="font-semibold">{value}</span>
      </div>
      <div className="bg-divider" style={{ height, borderRadius: height / 2 }}>
        <div className="grow-x h-full" style={{ width: `${Math.max(0, Math.min(1, ratio)) * 100}%`, background: color, borderRadius: height / 2 }} />
      </div>
    </div>
  )
}

/** Sıraya göre yeşil tonları: en çok → koyu */
export const GREEN_SCALE = ['#0F7A4A', '#3E9C6D', '#8CC9A6']

/* ---------- Durum görünümleri ---------- */

export function LoadingState({ label = 'Yükleniyor…' }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-3 py-10 text-sm text-muted">
      <span className="spinner size-4 rounded-full border-2 border-brand-border border-t-brand" />
      {label}
    </div>
  )
}

export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <Card role="alert" className="flex flex-wrap items-center gap-4 p-5">
      <span className="flex-1 text-sm text-high-text">{error.message || 'Bir şeyler ters gitti.'}</span>
      {onRetry && (
        <Button variant="outline" onClick={onRetry}>
          Tekrar dene
        </Button>
      )}
    </Card>
  )
}

/** Görsel olarak gizli, ekran okuyucuda görünür metin */
export function VisuallyHidden({ children }: { children: ReactNode }) {
  return <span className="sr-only">{children}</span>
}
