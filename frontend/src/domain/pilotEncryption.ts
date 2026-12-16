/* global CryptoKey, JsonWebKey, crypto, TextEncoder, TextDecoder */

export interface PilotEnvelope {
  version: 1
  iv: number[]
  ciphertext: number[]
  wrappedKey?: number[]
}

export interface PilotKeyMaterial {
  salt: number[]
  key: CryptoKey
}

export function createPilotKey(): Promise<CryptoKey> {
  return crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt'])
}

export async function exportPilotKey(key: CryptoKey): Promise<JsonWebKey> {
  return await crypto.subtle.exportKey('jwk', key)
}

export async function importPilotKey(jwk: JsonWebKey): Promise<CryptoKey> {
  return await crypto.subtle.importKey('jwk', jwk, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt'])
}

export async function derivePilotKey(passphrase: string, salt: number[]): Promise<CryptoKey> {
  if (passphrase.length < 12) throw new Error('PILOT_PASSPHRASE_TOO_SHORT')
  const material = await crypto.subtle.importKey('raw', new TextEncoder().encode(passphrase), 'PBKDF2', false, ['deriveKey'])
  return crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt: Uint8Array.from(salt), iterations: 310_000, hash: 'SHA-256' },
    material,
    { name: 'AES-GCM', length: 256 },
    true,
    ['encrypt', 'decrypt'],
  )
}

export async function createPilotKeyFromPassphrase(passphrase: string): Promise<PilotKeyMaterial> {
  const salt = Array.from(crypto.getRandomValues(new Uint8Array(16)))
  return { salt, key: await derivePilotKey(passphrase, salt) }
}

function context(workspaceId: string, filePurpose: string): Uint8Array<ArrayBuffer> {
  return new TextEncoder().encode(JSON.stringify(['vadhiyar-pilot', 1, workspaceId, filePurpose]))
}

export async function encryptPilotData(
  key: CryptoKey, workspaceId: string, filePurpose: string, value: unknown,
): Promise<PilotEnvelope> {
  const iv = crypto.getRandomValues(new Uint8Array(12))
  const ciphertext = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv, additionalData: context(workspaceId, filePurpose) },
    key,
    new TextEncoder().encode(JSON.stringify(value)),
  )
  return { version: 1, iv: Array.from(iv), ciphertext: Array.from(new Uint8Array(ciphertext)) }
}

export async function decryptPilotData(
  key: CryptoKey, workspaceId: string, filePurpose: string, envelope: PilotEnvelope,
): Promise<unknown> {
  if (!envelope || envelope.version !== 1 || !Array.isArray(envelope.iv) || envelope.iv.length !== 12 || !Array.isArray(envelope.ciphertext) || envelope.ciphertext.length === 0) {
    throw new Error('PILOT_ENVELOPE_INVALID')
  }
  const plaintext = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: Uint8Array.from(envelope.iv), additionalData: context(workspaceId, filePurpose) },
    key,
    Uint8Array.from(envelope.ciphertext),
  )
  return JSON.parse(new TextDecoder().decode(plaintext)) as unknown
}
