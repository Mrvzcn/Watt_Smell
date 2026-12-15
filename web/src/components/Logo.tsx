import { Icon } from './Icon'

export function LogoMark({ size = 36, radius = 10, icon = 20 }: { size?: number; radius?: number; icon?: number }) {
  return (
    <span className="flex shrink-0 items-center justify-center bg-lime" style={{ width: size, height: size, borderRadius: radius }}>
      <Icon name="bolt" size={icon} strokeWidth={2.2} color="#0F1A14" />
    </span>
  )
}
