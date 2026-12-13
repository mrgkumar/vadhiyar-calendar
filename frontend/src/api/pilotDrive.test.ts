// @vitest-environment node
import { expect, it, vi } from 'vitest'
import { createPilotDrive } from './pilotDrive'

it('creates a read-only named-user permission and rejects malformed emails', async () => {
  const request = vi.fn(async () => new Response('{}', { status: 200 }))
  const drive = createPilotDrive(() => 'fictional-token', request)
  await drive.share('file-1', 'assistant@example.test')
  expect(request).toHaveBeenCalledWith(
    'https://www.googleapis.com/drive/v3/files/file-1/permissions?sendNotificationEmail=true',
    expect.objectContaining({ method: 'POST', body: JSON.stringify({ type: 'user', role: 'reader', emailAddress: 'assistant@example.test' }) }),
  )
  await expect(drive.share('file-1', 'not-an-email')).rejects.toThrow('INVALID_ASSISTANT_EMAIL')
})
