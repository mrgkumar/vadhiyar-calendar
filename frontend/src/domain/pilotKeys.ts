/* global CryptoKey, CryptoKeyPair, crypto, JsonWebKey */

import { decryptPilotData, encryptPilotData, type PilotEnvelope } from './pilotEncryption'
import type { PilotMutationRequest } from './pilotRequests'

export interface AdminRequestKeyPair {
  publicKeyJwk: JsonWebKey
  privateKey: CryptoKey
}

export async function exportAdminPrivateKey(privateKey: CryptoKey): Promise<JsonWebKey> {
  return await crypto.subtle.exportKey('jwk', privateKey)
}

export async function importAdminPrivateKey(privateJwk: JsonWebKey): Promise<CryptoKey> {
  return await crypto.subtle.importKey('jwk', privateJwk, { name: 'RSA-OAEP', hash: 'SHA-256' }, true, ['decrypt'])
}

export async function createAdminRequestKeyPair(): Promise<AdminRequestKeyPair> {
  const pair = await crypto.subtle.generateKey(
    { name: 'RSA-OAEP', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: 'SHA-256' },
    true,
    ['encrypt', 'decrypt'],
  ) as CryptoKeyPair
  return { publicKeyJwk: await crypto.subtle.exportKey('jwk', pair.publicKey), privateKey: pair.privateKey }
}

export async function encryptRequestForAdmin(publicKeyJwk: JsonWebKey, request: PilotMutationRequest): Promise<PilotEnvelope & { wrappedKey: number[] }> {
  const publicKey = await crypto.subtle.importKey('jwk', publicKeyJwk, { name: 'RSA-OAEP', hash: 'SHA-256' }, false, ['encrypt'])
  const contentKey = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt'])
  const encrypted = await encryptPilotData(contentKey, request.workspaceId, 'assistant-requests', request)
  const rawContentKey = await crypto.subtle.exportKey('raw', contentKey)
  const wrappedKey = await crypto.subtle.encrypt({ name: 'RSA-OAEP' }, publicKey, rawContentKey)
  return { ...encrypted, wrappedKey: Array.from(new Uint8Array(wrappedKey)) }
}

export async function decryptRequestAsAdmin(privateKey: CryptoKey, workspaceId: string, envelope: PilotEnvelope & { wrappedKey: number[] }): Promise<PilotMutationRequest> {
  const rawContentKey = await crypto.subtle.decrypt({ name: 'RSA-OAEP' }, privateKey, Uint8Array.from(envelope.wrappedKey))
  const contentKey = await crypto.subtle.importKey('raw', rawContentKey, { name: 'AES-GCM' }, false, ['decrypt'])
  return await decryptPilotData(contentKey, workspaceId, 'assistant-requests', envelope) as PilotMutationRequest
}
