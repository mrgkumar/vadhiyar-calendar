import type { PilotEnvelope } from '../domain/pilotEncryption'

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
    async read(fileId: string): Promise<unknown> {
      const response = await send(`/drive/v3/files/${encodeURIComponent(fileId)}?alt=media`, {})
      return response.json() as Promise<unknown>
    },
    async write(fileId: string, envelope: PilotEnvelope): Promise<void> {
      await send(`/upload/drive/v3/files/${encodeURIComponent(fileId)}?uploadType=media`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(envelope),
      })
    },
  }
}
