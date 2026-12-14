/* global CryptoKey */

import { decryptPilotData, encryptPilotData, type PilotEnvelope } from './pilotEncryption'

export interface PilotFileStore {
  create(fileName: string, envelope: PilotEnvelope): Promise<{ id: string }>
  read(fileId: string): Promise<unknown>
  write(fileId: string, value: unknown): Promise<void>
}

export interface PilotAccessContext {
  workspaceId: string
  assistantId: string
  recipient: string
  expectedRecipient: string
  authorizationVersion: number
  expectedAuthorizationVersion: number
  expiresAt: string
  now?: Date
}

export type PilotAccessFailure =
  | 'WORKSPACE_MISMATCH'
  | 'ASSISTANT_INACTIVE'
  | 'RECIPIENT_MISMATCH'
  | 'AUTHORIZATION_VERSION_MISMATCH'
  | 'PROJECTION_EXPIRED'

export function validatePilotAccess(
  context: PilotAccessContext,
  activeAssistantIds: readonly string[],
): { ok: true } | { ok: false; reason: PilotAccessFailure } {
  if (!context.workspaceId.trim()) return { ok: false, reason: 'WORKSPACE_MISMATCH' }
  if (!activeAssistantIds.includes(context.assistantId)) return { ok: false, reason: 'ASSISTANT_INACTIVE' }
  if (context.recipient !== context.expectedRecipient) return { ok: false, reason: 'RECIPIENT_MISMATCH' }
  if (context.authorizationVersion !== context.expectedAuthorizationVersion) {
    return { ok: false, reason: 'AUTHORIZATION_VERSION_MISMATCH' }
  }
  const expiresAt = Date.parse(context.expiresAt)
  if (!Number.isFinite(expiresAt) || expiresAt <= (context.now ?? new Date()).getTime()) {
    return { ok: false, reason: 'PROJECTION_EXPIRED' }
  }
  return { ok: true }
}

export class EncryptedPilotWorkspace {
  constructor(
    private readonly store: PilotFileStore,
    private readonly workspaceId: string,
    private readonly key: CryptoKey,
  ) {}

  async create<T>(fileName: string, filePurpose: string, value: T): Promise<{ id: string }> {
    return this.store.create(fileName, await encryptPilotData(this.key, this.workspaceId, filePurpose, value))
  }

  async read<T>(fileId: string, filePurpose: string): Promise<T> {
    return await decryptPilotData(this.key, this.workspaceId, filePurpose, await this.store.read(fileId) as PilotEnvelope) as T
  }

  async write(fileId: string, filePurpose: string, value: unknown): Promise<void> {
    await this.store.write(fileId, await encryptPilotData(this.key, this.workspaceId, filePurpose, value))
  }
}
