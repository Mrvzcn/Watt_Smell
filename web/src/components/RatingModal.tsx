import { useState } from 'react'
import { Icon } from './Icon'
import { Modal } from './Modal'
import type { Rating } from '@/domain/types'
import { cx } from '@/lib/cx'

const TEXTS = ['', 'Hiç memnun değilim', 'Pek memnun değilim', 'Fena değil', 'Memnunum', 'Çok memnunum']

interface Props {
  open: boolean
  onClose: () => void
  onSubmit: (stars: number, comment: string) => Promise<void>
  /** Daha önce verilen puan; varsa form onunla açılır ve gönderilince güncellenir */
  initial?: Rating | null
}

/**
 * "Analizi değerlendir": 5 yıldız + yorum, gönderince teşekkür animasyonu.
 * Her açılışta temiz başlaması için yalnızca açıkken bağlanmalı (`{open && <RatingModal …/>}`).
 */
export function RatingModal({ open, onClose, onSubmit, initial }: Props) {
  const [stars, setStars] = useState(initial?.stars ?? 0)
  const [hover, setHover] = useState(0)
  const [comment, setComment] = useState(initial?.comment ?? '')
  const [sent, setSent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const send = async () => {
    if (!stars || busy) return
    setBusy(true)
    setError('')
    try {
      await onSubmit(stars, comment.trim())
      setSent(true)
      setComment('')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Puan kaydedilemedi.')
    } finally {
      setBusy(false)
    }
  }

  const shown = hover || stars

  return (
    <Modal open={open} onClose={onClose} labelledBy="rate-title">
      {!sent ? (
        <div className="flex flex-col gap-5">
          <div className="flex items-start justify-between gap-3">
            <div className="flex flex-col gap-1.5">
              <h2 id="rate-title" className="m-0 font-display text-[22px] font-bold">
                Bu analizden memnun kaldın mı?
              </h2>
              <p className="m-0 text-sm text-muted">Puanın, aracı geliştirmemize yardım ediyor.</p>
            </div>
            <button type="button" aria-label="Kapat" onClick={onClose} className="flex size-9 flex-none items-center justify-center rounded-[10px] border-none bg-divider">
              <Icon name="close" size={16} strokeWidth={2.2} color="#33403A" />
            </button>
          </div>
          <div className="flex justify-center gap-2" role="radiogroup" aria-label="Puan" onMouseLeave={() => setHover(0)}>
            {[1, 2, 3, 4, 5].map((i) => {
              const on = i <= shown
              return (
                <button
                  key={i}
                  type="button"
                  role="radio"
                  aria-checked={i === stars}
                  aria-label={`${i} yıldız`}
                  onClick={() => setStars(i)}
                  onMouseEnter={() => setHover(i)}
                  className="press size-12 border-none bg-transparent p-0"
                >
                  <svg aria-hidden="true" width="40" height="40" viewBox="0 0 24 24" fill={on ? '#E8A33D' : 'none'} stroke={on ? '#E8A33D' : '#A9B4AD'} strokeWidth="1.6" strokeLinejoin="round">
                    <path d="M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21l1.2-6.8-5-4.9 6.9-1z" />
                  </svg>
                </button>
              )
            })}
          </div>
          <span className="min-h-5 text-center text-sm font-semibold text-mid">{TEXTS[shown]}</span>
          <label className="flex flex-col gap-1.5 text-[13px] font-semibold">
            Yorum (isteğe bağlı)
            <textarea
              rows={3}
              placeholder="Neyi beğendin, ne eksikti?"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              maxLength={1000}
              className="box-border w-full resize-y rounded-xl border border-field px-3 py-2.5 text-sm font-normal outline-none focus:border-brand focus:shadow-[0_0_0_4px_rgba(15,122,74,.14)]"
            />
          </label>
          {error && (
            <p role="alert" className="m-0 text-sm font-semibold text-high-strong">
              {error}
            </p>
          )}
          <button
            type="button"
            onClick={send}
            disabled={!stars || busy}
            className={cx('h-12 rounded-xl border-none text-[15px] font-semibold text-white transition-colors', stars ? 'bg-brand hover:bg-brand-hover' : 'cursor-not-allowed bg-brand-disabled')}
          >
            Gönder
          </button>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-3.5 py-3 text-center">
          <span className="pop flex size-16 items-center justify-center rounded-full bg-brand">
            <Icon name="check" size={30} strokeWidth={3} color="#FFFFFF" pathClassName="draw" />
          </span>
          <h2 id="rate-title" className="m-0 font-display text-[22px] font-bold">
            Teşekkürler!
          </h2>
          <p className="m-0 text-sm text-muted">Değerlendirmen kaydedildi.</p>
          <button type="button" onClick={onClose} className="h-11 rounded-xl border border-field bg-white px-[22px] text-sm font-semibold">
            Kapat
          </button>
        </div>
      )}
    </Modal>
  )
}
