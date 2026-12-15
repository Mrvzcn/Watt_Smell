import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

interface ModalProps {
  open: boolean
  onClose: () => void
  labelledBy: string
  children: ReactNode
}

/** Erişilebilir pencere: Esc ile kapanır, odak içeride kalır, kapanınca eski yerine döner. */
export function Modal({ open, onClose, labelledBy, children }: ModalProps) {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const previous = document.activeElement as HTMLElement | null
    const node = ref.current
    node?.querySelector<HTMLElement>('button, [href], input, textarea, select')?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
      if (e.key === 'Tab' && node) {
        const f = node.querySelectorAll<HTMLElement>('button:not(:disabled), [href], input, textarea, select')
        if (!f.length) return
        const first = f[0]
        const last = f[f.length - 1]
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault()
          last.focus()
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault()
          first.focus()
        }
      }
    }
    document.addEventListener('keydown', onKey)
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = overflow
      previous?.focus()
    }
  }, [open, onClose])

  if (!open) return null
  return createPortal(
    <div
      className="fade-in fixed inset-0 z-40 flex items-start justify-center overflow-y-auto bg-[rgba(15,26,20,.55)] px-6 pt-[min(140px,12vh)] pb-6"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        className="pop flex w-full max-w-[460px] flex-col gap-5 rounded-[20px] bg-white p-7 shadow-[0_24px_60px_rgba(15,26,20,.25)]"
      >
        {children}
      </div>
    </div>,
    document.body,
  )
}
