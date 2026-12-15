import { describe, expect, it } from 'vitest'
import { MAX_UPLOAD_BYTES, validateGithub, validateZip } from './validation'

const fakeFile = (name: string, size: number) => ({ name, size }) as File

describe('yükleme ön kontrolü', () => {
  it('zip dışı ve çok büyük dosyaları reddeder', () => {
    expect(validateZip(null)).not.toBeNull()
    expect(validateZip(fakeFile('proje.rar', 10))).not.toBeNull()
    expect(validateZip(fakeFile('proje.zip', MAX_UPLOAD_BYTES + 1))).not.toBeNull()
    expect(validateZip(fakeFile('Proje.ZIP', 1024))).toBeNull()
  })

  it('yalnızca github.com depo adreslerini kabul eder', () => {
    expect(validateGithub('https://github.com/ekip/fittracker', 'main')).toBeNull()
    expect(validateGithub('https://github.com/ekip/fittracker.git', '')).toBeNull()
    expect(validateGithub('http://github.com/ekip/x', '')).not.toBeNull()
    expect(validateGithub('https://evil.com/ekip/x', '')).not.toBeNull()
    expect(validateGithub('https://github.com/ekip/x', '../etc')).not.toBeNull()
  })
})
