import { readToken } from '@/auth/session'
import { createHttpApi } from './httpApi'
import { createMockApi } from './mockApi'
import type { WattSmellApi } from './types'

/**
 * Uygulamanın kullandığı API.
 *
 * `web/.env` içinde `VITE_API_URL` doluysa (ör. http://localhost:8000) giriş ve analizler
 * gerçek sunucuda (server/, FastAPI) yapılır. Boşsa her şey örnek veriyle çalışır;
 * böylece sunucuyu kurmadan da arayüz geliştirilebilir. Ekranlar yalnızca WattSmellApi'yi bilir.
 */
const sunucu = import.meta.env.VITE_API_URL?.trim()

export const api: WattSmellApi = sunucu ? createHttpApi(sunucu, createMockApi(), readToken) : createMockApi()

export type { WattSmellApi } from './types'
export { ApiError } from './types'
