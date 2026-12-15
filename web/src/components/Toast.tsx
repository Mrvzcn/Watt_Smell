import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from 'react'

interface ToastItem {
  id: number
  text: string
}

const ToastContext = createContext<(text: string) => void>(() => {})

/** Kısa bilgi mesajları (ör. "Rol güncellendi"). Ekran okuyucuya da duyurulur. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([])
  const nextId = useRef(1)

  const notify = useCallback((text: string) => {
    const id = nextId.current++
    setItems((xs) => [...xs.slice(-2), { id, text }])
    setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), 3200)
  }, [])

  const value = useMemo(() => notify, [notify])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed right-6 bottom-6 z-50 flex flex-col items-end gap-2">
        {items.map((t) => (
          <div key={t.id} className="pop-sm flex items-center gap-2.5 rounded-xl bg-panel px-4 py-3 text-sm font-medium text-white shadow-[0_12px_32px_rgba(15,26,20,.25)]">
            <span className="size-2 rounded-full bg-lime" />
            {t.text}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  return useContext(ToastContext)
}
