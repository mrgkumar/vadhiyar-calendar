// @vitest-environment node
import { expect, it } from 'vitest'
import { createPilotKeyFromPassphrase } from './pilotEncryption'
import { EncryptedPilotWorkspace, validatePilotAccess, type PilotFileStore } from './pilotWorkspace'

class MemoryPilotFiles implements PilotFileStore {
  private readonly files = new Map<string, unknown>()
  create(fileName: string, value: unknown): Promise<{ id: string }> { const id = `file-${fileName}`; this.files.set(id, value); return Promise.resolve({ id }) }
  read(fileId: string): Promise<unknown> { return Promise.resolve(this.files.get(fileId)) }
  write(fileId: string, value: unknown): Promise<void> { this.files.set(fileId, value); return Promise.resolve() }
}

it('keeps workspace storage encrypted behind the file store interface', async () => {
  const material = await createPilotKeyFromPassphrase('demo-pilot-passphrase')
  const files = new MemoryPilotFiles()
  const workspace = new EncryptedPilotWorkspace(files, 'demo-workspace', material.key)
  await expect(workspace.create('master-file', 'master', { title: 'Demo ceremony' })).resolves.toEqual({ id: 'file-master-file' })
})

it('rejects a projection when its workspace, recipient, authorization, or expiry is unsafe', () => {
  const base = {
    workspaceId: 'workspace-1',
    assistantId: 'assistant-1',
    recipient: 'assistant-key-1',
    expectedRecipient: 'assistant-key-1',
    authorizationVersion: 3,
    expectedAuthorizationVersion: 3,
    expiresAt: '2026-12-15T00:00:00.000Z',
    now: new Date('2026-12-14T12:00:00.000Z'),
  }
  expect(validatePilotAccess(base, ['assistant-1'])).toEqual({ ok: true })
  expect(validatePilotAccess({ ...base, workspaceId: '' }, ['assistant-1'])).toEqual({ ok: false, reason: 'WORKSPACE_MISMATCH' })
  expect(validatePilotAccess(base, [])).toEqual({ ok: false, reason: 'ASSISTANT_INACTIVE' })
  expect(validatePilotAccess({ ...base, recipient: 'other-key' }, ['assistant-1'])).toEqual({ ok: false, reason: 'RECIPIENT_MISMATCH' })
  expect(validatePilotAccess({ ...base, authorizationVersion: 2 }, ['assistant-1'])).toEqual({ ok: false, reason: 'AUTHORIZATION_VERSION_MISMATCH' })
  expect(validatePilotAccess({ ...base, expiresAt: '2026-12-14T11:59:59.000Z' }, ['assistant-1'])).toEqual({ ok: false, reason: 'PROJECTION_EXPIRED' })
})
