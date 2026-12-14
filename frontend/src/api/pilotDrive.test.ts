// @vitest-environment node
/* global RequestInfo, RequestInit, URL */
import { expect, it, vi } from 'vitest'
import { createPilotDrive, createPilotRequestChannel } from './pilotDrive'

it('creates a read-only named-user permission and rejects malformed emails', async () => {
  const request = vi.fn(async () => new Response('{}', { status: 200 }))
  const drive = createPilotDrive(() => 'demo-token', request)
  await drive.share('file-1', 'assistant@example.test')
  expect(request).toHaveBeenCalledWith(
    'https://www.googleapis.com/drive/v3/files/file-1/permissions?sendNotificationEmail=true',
    expect.objectContaining({ method: 'POST', body: JSON.stringify({ type: 'user', role: 'reader', emailAddress: 'assistant@example.test' }) }),
  )
  await expect(drive.share('file-1', 'not-an-email')).rejects.toThrow('INVALID_ASSISTANT_EMAIL')
})

it('reads file metadata without downloading encrypted content', async () => {
  const request = vi.fn(async () => new Response(JSON.stringify({ id: 'file-1', name: 'projection.enc', appProperties: { salt: '[1,2]' } }), { status: 200 }))
  const metadata = await createPilotDrive(() => 'demo-token', request).metadata('file-1')
  expect(metadata).toEqual({ id: 'file-1', name: 'projection.enc', appProperties: { salt: '[1,2]' } })
  expect(request).toHaveBeenCalledWith('https://www.googleapis.com/drive/v3/files/file-1?fields=id,name,appProperties', expect.anything())
})

it('creates a request channel with public-key metadata and writer permission', async () => {
  const request = vi.fn(async (_url: RequestInfo | URL, options?: RequestInit) => {
    const url = String(_url)
    if (options?.method === 'POST' && url.includes('/permissions')) return new Response('{}', { status: 200 })
    return new Response(JSON.stringify({ id: 'request-file-1' }), { status: 200 })
  })
  const drive = createPilotDrive(() => 'demo-token', request)
  await createPilotRequestChannel(drive, 'workspace-1', 'assistant@example.test', { kty: 'RSA', alg: 'RSA-OAEP-256', n: 'demo', e: 'AQAB' })
  expect(request).toHaveBeenCalledWith(expect.stringContaining('/upload/drive/v3/files'), expect.objectContaining({ method: 'POST' }))
  expect(request).toHaveBeenCalledWith(
    expect.stringContaining('/permissions'),
    expect.objectContaining({ body: JSON.stringify({ type: 'user', role: 'writer', emailAddress: 'assistant@example.test' }) }),
  )
  expect(request).toHaveBeenCalledWith(expect.stringContaining('/upload/drive/v3/files'), expect.objectContaining({ body: expect.stringContaining('"assistantId":"assistant@example.test"') }))
})

it('resolves the current Drive account without reading file content', async () => {
  const request = vi.fn(async () => new Response(JSON.stringify({ user: { emailAddress: 'assistant@example.test', permissionId: 'permission-1' } }), { status: 200 }))
  await expect(createPilotDrive(() => 'demo-token', request).about()).resolves.toEqual({ emailAddress: 'assistant@example.test', permissionId: 'permission-1' })
})
