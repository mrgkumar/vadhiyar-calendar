export type PilotRecoveryAction = 'RETRY' | 'RECONNECT' | 'CONTACT_ADMIN' | 'RESELECT_FILE'

export interface PilotUserError {
  message: string
  action: PilotRecoveryAction
}

export function describePilotError(error: unknown): PilotUserError {
  const code = error instanceof Error ? error.message : String(error)
  if (code.includes('PASS') || code.includes('decrypt') || code.includes('OperationError')) {
    return { message: 'The passphrase did not unlock this file. Re-enter it or contact the admin; it cannot be recovered by this app.', action: 'CONTACT_ADMIN' }
  }
  if (code.includes('PILOT_ENVELOPE_INVALID')) {
    return { message: 'The selected pilot file is malformed or incomplete. Reselect the dedicated pilot file and try again.', action: 'RESELECT_FILE' }
  }
  if (code.includes('EXPIRED') || code.includes('REVOKED') || code.includes('AUTHORIZATION_VERSION')) {
    return { message: 'This projection is no longer authorized. Contact the admin for a refreshed projection.', action: 'CONTACT_ADMIN' }
  }
  if (code.includes('404') || code.includes('FILE') || code.includes('PICKER')) {
    return { message: 'The selected Drive file is unavailable. Reselect the dedicated pilot file and try again.', action: 'RESELECT_FILE' }
  }
  if (code.includes('authorization') || code.includes('token') || code.includes('Google')) {
    return { message: 'Google authorization is unavailable. Reconnect the account and try again.', action: 'RECONNECT' }
  }
  return { message: 'The pilot operation could not be completed. Retry after checking the connection.', action: 'RETRY' }
}
