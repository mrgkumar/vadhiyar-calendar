// @vitest-environment node
/* global JsonWebKey */
import { expect, it } from 'vitest'
import { createPilotKey, createPilotKeyFromPassphrase, decryptPilotData, encryptPilotData, derivePilotKey, exportPilotKey, importPilotKey } from './pilotEncryption'

it('round-trips encrypted data and binds it to its workspace and file purpose', async () => {
  const key = await createPilotKey()
  const value = { label: 'Demo ceremony' }
  const envelope = await encryptPilotData(key, 'pilot', 'master', value)
  expect(await decryptPilotData(key, 'pilot', 'master', envelope)).toEqual(value)
  await expect(decryptPilotData(key, 'other', 'master', envelope)).rejects.toThrow()
  await expect(decryptPilotData(key, 'pilot', 'projection', envelope)).rejects.toThrow()
  envelope.ciphertext[0] ^= 1
  await expect(decryptPilotData(key, 'pilot', 'master', envelope)).rejects.toThrow()
})

it('rejects malformed encrypted envelopes with a stable recovery code', async () => {
  const key = await createPilotKey()
  await expect(decryptPilotData(key, 'pilot', 'master', { version: 1, iv: [], ciphertext: [] })).rejects.toThrow('PILOT_ENVELOPE_INVALID')
  await expect(decryptPilotData(key, 'pilot', 'master', { version: 1, iv: [1, 2, 3], ciphertext: [1] })).rejects.toThrow('PILOT_ENVELOPE_INVALID')
})

it('derives the same key from a passphrase and rejects short passphrases', async () => {
  const material = await createPilotKeyFromPassphrase('demo-pilot-passphrase')
  const rederived = await derivePilotKey('demo-pilot-passphrase', material.salt)
  const envelope = await encryptPilotData(material.key, 'pilot', 'master', { version: 1 })
  expect(await decryptPilotData(rederived, 'pilot', 'master', envelope)).toEqual({ version: 1 })
  await expect(derivePilotKey('short', material.salt)).rejects.toThrow('PILOT_PASSPHRASE_TOO_SHORT')
})

it('round-trips an assistant projection key through an admin-encrypted envelope', async () => {
  const adminKey = await createPilotKey()
  const projectionKey = await createPilotKey()
  const envelope = await encryptPilotData(adminKey, 'pilot', 'assistant-projection-key', await exportPilotKey(projectionKey))
  const restored = await importPilotKey(await decryptPilotData(adminKey, 'pilot', 'assistant-projection-key', envelope) as JsonWebKey)
  expect(await decryptPilotData(restored, 'pilot', 'assistant-projection', await encryptPilotData(projectionKey, 'pilot', 'assistant-projection', { ok: true }))).toEqual({ ok: true })
})
