import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, beforeEach } from 'vitest'
import { api } from '@/api'
import { createMockApi } from '@/api/mockApi'

// Her test örnek verinin temiz bir kopyasıyla başlasın (bir testteki oy / yok sayma diğerine taşınmasın).
beforeEach(() => {
  Object.assign(api, createMockApi())
})

afterEach(() => {
  cleanup()
  localStorage.clear()
  sessionStorage.clear()
})

// jsdom matchMedia içermez
if (!window.matchMedia) {
  window.matchMedia = (query: string) =>
    ({
      matches: false,
      media: query,
      onchange: null,
      addEventListener: () => {},
      removeEventListener: () => {},
      addListener: () => {},
      removeListener: () => {},
      dispatchEvent: () => false,
    }) as MediaQueryList
}
