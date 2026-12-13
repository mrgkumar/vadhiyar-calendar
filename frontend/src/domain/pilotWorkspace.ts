/* global CryptoKey */

import { decryptPilotData, encryptPilotData, type PilotEnvelope } from './pilotEncryption'

export interface PilotFileStore {
  create(fileName: string, envelope: PilotEnvelope): Promise<{ id: string }>
  read(fileId: string): Promise<unknown>
  write(fileId: string, envelope: PilotEnvelope): Promise<void>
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
