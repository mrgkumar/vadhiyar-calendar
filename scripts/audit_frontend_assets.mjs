import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(fileURLToPath(new URL('..', import.meta.url)), 'frontend', 'dist')
if (!existsSync(root)) {
  console.error(`asset audit: missing ${root}; run npm run build first`)
  process.exit(1)
}

const forbidden = [
  /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/i,
  /client_secret/i,
  /ya29\.[0-9A-Za-z_-]+/,
  /(?:passphrase|password)\s*[:=]\s*["'][^"']{8,}["']/i,
]
const files = []
function walk(directory) {
  for (const name of readdirSync(directory)) {
    const path = join(directory, name)
    if (statSync(path).isDirectory()) walk(path)
    else files.push(path)
  }
}
walk(root)
const violations = []
for (const path of files) {
  const content = readFileSync(path, 'utf8')
  for (const pattern of forbidden) if (pattern.test(content)) violations.push(`${path}: ${pattern}`)
}
if (violations.length) {
  console.error('asset audit: forbidden material found')
  console.error(violations.join('\n'))
  process.exit(1)
}
console.log(`asset audit: OK (${files.length} built files scanned)`)
