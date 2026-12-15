import { createMockApi } from './mockApi'
import type { WattSmellApi } from './types'

/**
 * Uygulamanın kullandığı API.
 *
 * Şimdilik örnek veriyle çalışır (Görev 15). Sunucu hazır olunca (Görev 21)
 * `createHttpApi(import.meta.env.VITE_API_URL)` gibi WattSmellApi'yi uygulayan bir
 * sınıf yazılıp burada seçilir; ekranlarda değişiklik gerekmez.
 */
export const api: WattSmellApi = createMockApi()

export type { WattSmellApi } from './types'
export { ApiError } from './types'
