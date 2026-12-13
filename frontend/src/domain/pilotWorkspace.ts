/* global CryptoKey */

import { decryptPilotData, encryptPilotData, type PilotEnvelope } from './pilotEncryption'

export interface PilotFileStore {
  read(fileId: string): Promise<unknown>
  write(fileId: string, envelope: PilotEnvelope): Promise<void>
}

export class EncryptedPilotWorkspace {
  constructor(
    private readonly store: PilotFileStore,
    private readonly workspaceId: string,
    private readonly key: CryptoKey,
  ) {}

  async read<T>(fileId: string, filePurpose: string): Promise<T> {
    return await decryptPilotData(this.key, this.workspaceId, filePurpose, await this.store.read(fileId) as PilotEnvelope) as T
  }

  async write(fileId: string, filePurpose: string, value: unknown): Promise<void> {
    await this.store.write(fileId, await encryptPilotData(this.key, this.workspaceId, filePurpose, value))
  }
}
