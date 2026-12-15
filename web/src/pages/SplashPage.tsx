import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router'
import { useAuth } from '@/auth/AuthContext'
import { prefersReducedMotion } from '@/hooks/usePrefersReducedMotion'

const DURATION_MS = 2800
const HOLD_MS = 500
const LEAVE_MS = 450

const easeInOutCubic = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2)

/**
 * Açılış: "WattSmell" yazısı aşağıdan yukarı dolar, sayaç %0→%100 ilerler,
 * bitince solarak girişe (oturum varsa Dashboard'a) geçer.
 */
export function SplashPage() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [p, setP] = useState(() => (prefersReducedMotion() ? 1 : 0))
  const [leaving, setLeaving] = useState(false)
  const target = useRef(user ? '/dashboard' : '/login')

  useEffect(() => {
    let raf = 0
    const timers: number[] = []
    const finish = (hold: number) => {
      timers.push(
        window.setTimeout(() => {
          setLeaving(true)
          timers.push(window.setTimeout(() => navigate(target.current, { replace: true }), LEAVE_MS))
        }, hold),
      )
    }
    if (prefersReducedMotion()) {
      finish(800)
    } else {
      const t0 = performance.now()
      const tick = (now: number) => {
        const x = Math.min(1, (now - t0) / DURATION_MS)
        setP(easeInOutCubic(x))
        if (x < 1) raf = requestAnimationFrame(tick)
        else finish(HOLD_MS)
      }
      raf = requestAnimationFrame(tick)
    }
    return () => {
      cancelAnimationFrame(raf)
      timers.forEach(clearTimeout)
    }
  }, [navigate])

  const top = (1 - p) * 100
  const done = p >= 1

  return (
    <div
      className="relative box-border flex min-h-screen flex-col items-center justify-center gap-9 overflow-hidden bg-splash px-6 py-12 font-sans text-white transition-[opacity,transform] duration-[450ms] ease-out"
      style={{ opacity: leaving ? 0 : 1, transform: `scale(${leaving ? 1.04 : 1})` }}
    >
      <div className="splash-dots" />
      <h1 className="relative m-0 inline-block">
        <span className="splash-word block text-transparent [-webkit-text-stroke:2px_rgba(184,240,74,.28)]">WattSmell</span>
        <span aria-hidden="true" className="absolute inset-0" style={{ clipPath: `inset(${top.toFixed(2)}% 0 0 0)` }}>
          <span className="splash-word block">
            <span className="text-lime">Watt</span>
            <span className="text-white">Smell</span>
          </span>
        </span>
        <span
          aria-hidden="true"
          className="absolute -right-[2%] -left-[2%] h-0.5 rounded-sm bg-lime shadow-[0_0_18px_4px_rgba(184,240,74,.55)] transition-opacity duration-500"
          style={{ top: `calc(${top.toFixed(2)}% - 1px)`, opacity: done ? 0 : 1 }}
        />
      </h1>

      <div className="flex w-[min(420px,80vw)] items-center gap-4">
        <div
          className="h-[3px] flex-1 overflow-hidden rounded-sm bg-splash-track"
          role="progressbar"
          aria-label="Yükleniyor"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.round(p * 100)}
        >
          <div className="h-full bg-lime" style={{ width: `${(p * 100).toFixed(1)}%` }} />
        </div>
        <span className="w-11 text-right font-mono text-sm font-medium text-lime">%{Math.round(p * 100)}</span>
      </div>
    </div>
  )
}
