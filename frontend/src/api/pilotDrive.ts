/* global crypto, JsonWebKey */

import { requestKeyFingerprint, type PilotRequestFile } from '../domain/pilotRequests'

export function createPilotDrive(accessToken: () => string, request = fetch) {
  async function send(path: string, options: NonNullable<Parameters<typeof fetch>[1]>): Promise<Response> {
    const token = accessToken()
    if (!token) throw new Error('Google Drive authorization is required')
    const response = await request(`https://www.googleapis.com${path}`, {
      ...options,
      headers: { Authorization: `Bearer ${token}`, ...options.headers },
      redirect: 'error',
    })
    if (!response.ok) throw new Error(`Google Drive request failed (${response.status})`)
    return response
  }

  return {
    async create(fileName: string, value: unknown, appProperties: Record<string, string> = {}): Promise<{ id: string }> {
      const boundary = `pilot-${crypto.randomUUID()}`
      const body = [
        `--${boundary}`,
        'Content-Type: application/json; charset=UTF-8',
        '',
        JSON.stringify({ name: fileName, mimeType: 'application/octet-stream', appProperties }),
        `--${boundary}`,
        'Content-Type: application/json',
        '',
        JSON.stringify(value),
        `--${boundary}--`,
        '',
      ].join('\r\n')
      const response = await send('/upload/drive/v3/files?uploadType=multipart&fields=id', {
        method: 'POST',
        headers: { 'Content-Type': `multipart/related; boundary=${boundary}` },
        body,
      })
      return response.json() as Promise<{ id: string }>
    },
    async read(fileId: string): Promise<unknown> {
      const response = await send(`/drive/v3/files/${encodeURIComponent(fileId)}?alt=media`, {})
      return response.json() as Promise<unknown>
    },
    async metadata(fileId: string): Promise<{ id: string; name: string; appProperties?: Record<string, string> }> {
      const response = await send(`/drive/v3/files/${encodeURIComponent(fileId)}?fields=id,name,appProperties`, {})
      return response.json() as Promise<{ id: string; name: string; appProperties?: Record<string, string> }>
    },
    async about(): Promise<{ emailAddress?: string; permissionId?: string }> {
      const response = await send('/drive/v3/about?fields=user(emailAddress,permissionId)', {})
      const body = await response.json() as { user?: { emailAddress?: string; permissionId?: string } }
      return body.user ?? {}
    },
    async write(fileId: string, value: unknown): Promise<void> {
      await send(`/upload/drive/v3/files/${encodeURIComponent(fileId)}?uploadType=media`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(value),
      })
    },
    async share(fileId: string, emailAddress: string, role: 'reader' | 'writer' = 'reader'): Promise<void> {
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailAddress)) throw new Error('INVALID_ASSISTANT_EMAIL')
      await send(`/drive/v3/files/${encodeURIComponent(fileId)}/permissions?sendNotificationEmail=true`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: 'user', role, emailAddress }),
      })
    },
  }
}

export async function createPilotRequestChannel(
  drive: ReturnType<typeof createPilotDrive>,
  workspaceId: string,
  assistantEmail: string,
  publicKeyJwk: JsonWebKey,
  assistantId = assistantEmail,
): Promise<{ id: string }> {
  const keyFingerprint = requestKeyFingerprint(publicKeyJwk)
  const created = await drive.create('vadhiyar-pilot-assistant-requests.enc', { version: 1, workspaceId, assistantId, recipient: assistantEmail, requestKeyFingerprint: keyFingerprint, writerMode: 'SINGLE_ASSISTANT', requests: [] } satisfies PilotRequestFile, {
    purpose: 'assistant-requests',
    workspaceId,
    assistantId,
    recipient: assistantEmail,
    requestKeyFingerprint: keyFingerprint,
    requestPublicKeyJwk: JSON.stringify(publicKeyJwk),
  })
  await drive.share(created.id, assistantEmail, 'writer')
  return created
}
