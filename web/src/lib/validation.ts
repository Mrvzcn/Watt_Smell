export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const GITHUB_RE = /^https:\/\/github\.com\/[A-Za-z0-9-]+\/[A-Za-z0-9._-]+?(\.git)?\/?$/
const BRANCH_RE = /^[A-Za-z0-9._/-]{1,100}$/

export function isEmail(v: string): boolean {
  return EMAIL_RE.test(v.trim())
}

/**
 * İstemci tarafı ön kontrol. Asıl güvenlik kontrolü (boyut, zip içi yollar) sunucudadır;
 * yüklenen kod hiçbir zaman derlenmez veya çalıştırılmaz.
 */
export function validateZip(file: File | null): string | null {
  if (!file) return 'Bir .zip dosyası seç.'
  if (!file.name.toLowerCase().endsWith('.zip')) return 'Yalnızca .zip dosyası yüklenebilir.'
  if (file.size > MAX_UPLOAD_BYTES) return 'Dosya 50 MB sınırını aşıyor.'
  if (file.size === 0) return 'Dosya boş görünüyor.'
  return null
}

export function validateGithub(url: string, branch: string): string | null {
  if (!GITHUB_RE.test(url.trim())) return 'Adres https://github.com/kullanici/proje biçiminde olmalı.'
  if (branch.trim() && (!BRANCH_RE.test(branch.trim()) || branch.includes('..'))) return 'Dal adı geçersiz.'
  return null
}
