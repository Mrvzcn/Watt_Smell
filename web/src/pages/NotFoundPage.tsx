import { ButtonLink } from '@/components/ui'

export function NotFoundPage() {
  return (
    <div className="bgfx flex min-h-screen flex-col items-center justify-center gap-4 px-6 text-center">
      <span className="font-display text-[72px] leading-none font-bold text-brand">404</span>
      <h1 className="m-0 font-display text-2xl font-bold">Sayfa bulunamadı</h1>
      <p className="m-0 text-[15px] text-muted">Aradığın sayfa taşınmış ya da hiç olmamış olabilir.</p>
      <ButtonLink to="/dashboard">Dashboard'a dön</ButtonLink>
    </div>
  )
}
