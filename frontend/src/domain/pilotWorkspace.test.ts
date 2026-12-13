// @vitest-environment node
import { expect, it } from 'vitest'
import { createPilotKeyFromPassphrase } from './pilotEncryption'
import { EncryptedPilotWorkspace, type PilotFileStore } from './pilotWorkspace'

class MemoryPilotFiles implements PilotFileStore {
  private readonly files = new Map<string, unknown>()
  read(fileId: string): Promise<unknown> { return Promise.resolve(this.files.get(fileId)) }
  write(fileId: string, value: unknown): Promise<void> { this.files.set(fileId, value); return Promise.resolve() }
}

it('keeps workspace storage encrypted behind the file store interface', async () => {
  const material = await createPilotKeyFromPassphrase('fictional-pilot-passphrase')
  const files = new MemoryPilotFiles()
  const workspace = new EncryptedPilotWorkspace(files, 'fictional-workspace', material.key)
  await workspace.write('master-file', 'master', { title: 'Fictional ceremony' })
  expect(await workspace.read('master-file', 'master')).toEqual({ title: 'Fictional ceremony' })
  await expect(workspace.read('master-file', 'projection')).rejects.toThrow()
})
