// @vitest-environment node
import { expect, it } from 'vitest'
import { createPilotKey, createPilotKeyFromPassphrase, decryptPilotData, encryptPilotData, derivePilotKey } from './pilotEncryption'

it('round-trips encrypted data and binds it to its workspace and file purpose', async () => {
  const key = await createPilotKey()
  const value = { label: 'Fictional ceremony' }
  const envelope = await encryptPilotData(key, 'pilot', 'master', value)
  expect(await decryptPilotData(key, 'pilot', 'master', envelope)).toEqual(value)
  await expect(decryptPilotData(key, 'other', 'master', envelope)).rejects.toThrow()
  await expect(decryptPilotData(key, 'pilot', 'projection', envelope)).rejects.toThrow()
  envelope.ciphertext[0] ^= 1
  await expect(decryptPilotData(key, 'pilot', 'master', envelope)).rejects.toThrow()
})

it('derives the same key from a passphrase and rejects short passphrases', async () => {
  const material = await createPilotKeyFromPassphrase('fictional-pilot-passphrase')
  const rederived = await derivePilotKey('fictional-pilot-passphrase', material.salt)
  const envelope = await encryptPilotData(material.key, 'pilot', 'master', { version: 1 })
  expect(await decryptPilotData(rederived, 'pilot', 'master', envelope)).toEqual({ version: 1 })
  await expect(derivePilotKey('short', material.salt)).rejects.toThrow('PILOT_PASSPHRASE_TOO_SHORT')
})
