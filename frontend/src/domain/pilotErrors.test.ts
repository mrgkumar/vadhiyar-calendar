import { expect, it } from 'vitest'
import { describePilotError } from './pilotErrors'

it('gives recovery guidance without promising passphrase recovery', () => {
  expect(describePilotError(new Error('OperationError decrypt failed'))).toEqual({
    message: 'The passphrase did not unlock this file. Re-enter it or contact the admin; it cannot be recovered by this app.',
    action: 'CONTACT_ADMIN',
  })
  expect(describePilotError(new Error('PROJECTION_EXPIRED_OR_REVOKED')).action).toBe('CONTACT_ADMIN')
  expect(describePilotError(new Error('PILOT_ENVELOPE_INVALID')).action).toBe('RESELECT_FILE')
  expect(describePilotError(new Error('Google Drive request failed (404)')).action).toBe('RESELECT_FILE')
})
