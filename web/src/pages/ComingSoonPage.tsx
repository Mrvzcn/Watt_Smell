import { Icon, type IconName } from '@/components/Icon'
import { ButtonLink, Card, PageHeader } from '@/components/ui'

/** Menüde olup henüz ekranı tasarlanmamış bölümler (Ayarlar, P2) */
export function ComingSoonPage({ title, icon, text }: { title: string; icon: IconName; text: string }) {
  return (
    <>
      <PageHeader title={title} />
      <Card className="fu-quick d1 flex max-w-[560px] flex-col items-start gap-4 p-6">
        <span className="flex size-12 items-center justify-center rounded-xl bg-brand-soft">
          <Icon name={icon} size={22} color="#0F7A4A" />
        </span>
        <p className="m-0 text-sm leading-relaxed text-mid">{text}</p>
        <ButtonLink to="/dashboard" variant="outline">
          Dashboard'a dön
        </ButtonLink>
      </Card>
    </>
  )
}
