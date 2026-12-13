// @vitest-environment node
import { expect, it } from 'vitest'
import { decryptRequestAsAdmin, encryptRequestForAdmin, createAdminRequestKeyPair } from './pilotKeys'
import type { PilotMutationRequest } from './pilotRequests'

const request: PilotMutationRequest = {
  requestId: 'request-1', workspaceId: 'workspace', assistantId: 'assistant', assignmentId: 'assignment-1',
  expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT', createdAt: '2026-01-01T00:00:00Z',
}

it('encrypts a request with the public key and decrypts only with the admin private key', async () => {
  const keyPair = await createAdminRequestKeyPair()
  const envelope = await encryptRequestForAdmin(keyPair.publicKeyJwk, request)

  expect(envelope.wrappedKey).toBeInstanceOf(Array)
  expect(await decryptRequestAsAdmin(keyPair.privateKey, 'workspace', envelope)).toEqual(request)
  await expect(decryptRequestAsAdmin(keyPair.privateKey, 'other-workspace', envelope)).rejects.toThrow()
})

it('rejects altered requests and a different private key', async () => {
  const keyPair = await createAdminRequestKeyPair()
  const otherKeyPair = await createAdminRequestKeyPair()
  const envelope = await encryptRequestForAdmin(keyPair.publicKeyJwk, request)
  envelope.ciphertext[0] ^= 1

  await expect(decryptRequestAsAdmin(keyPair.privateKey, 'workspace', envelope)).rejects.toThrow()
  const freshEnvelope = await encryptRequestForAdmin(keyPair.publicKeyJwk, request)
  await expect(decryptRequestAsAdmin(otherKeyPair.privateKey, 'workspace', freshEnvelope)).rejects.toThrow()
})

it('exposes only a public JWK for projection distribution', async () => {
  const keyPair = await createAdminRequestKeyPair()
  expect(keyPair.publicKeyJwk).toMatchObject({ kty: 'RSA', alg: 'RSA-OAEP-256' })
  expect(Object.keys(keyPair.publicKeyJwk)).not.toEqual(expect.arrayContaining(['d', 'p', 'q', 'dp', 'dq', 'qi']))
})
