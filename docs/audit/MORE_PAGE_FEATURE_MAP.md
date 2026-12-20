# More page feature map

The More page is a control centre. Existing business handlers remain owned by
`frontend/src/app/App.tsx`; this redesign changes grouping and presentation only.

| Existing capability | New location | Notes |
|---|---|---|
| Private Drive pilot connection, encrypted workspace creation/unlock | Workspace connection | Existing GIS, Drive REST, encryption and Picker flows are unchanged. |
| Assistant projection selection/unlock | Workspace connection | Remains available to assistants; no credentials or passphrases are displayed. |
| Panchangam and Sankalpam | Daily tools | More contains links only. Full calculation, timeline, wheels and recitation remain on `/panchangam`. |
| Today / field actions | Daily tools | Links to the existing cached Today route. |
| Tasks | Operations | Existing cached tasks and detail links are retained. |
| Offline outbox | Operations | Existing pending/review state and retry action are retained. |
| Calendar projection queue | Operations | Existing retry action is retained. |
| Intake review queue | Operations | Existing detail links are retained. |
| Series health | Operations | Existing reconciliation/generation controls are retained. |
| Operational risks | Operations | Existing acknowledge/resolve/dismiss actions are retained. |
| Authorized users | Administration | Admin-only visibility and existing authorization callbacks are retained. |
| Intake import and Panchangam import | Data management | Existing admin/API guards remain in force. |
| Ceremony and series creation | Data management | Existing forms and outbox behavior are retained. |
| Event types | Data management / catalog | Existing catalog edit/create controls are retained. |
| Colleagues and contacts | Data management / people | Existing edit/archive/create controls are retained. |
| Last synchronization metadata | Workspace summary | Uses only the already loaded `SyncState`; no page-entry fetch was added. |

## Intentionally not changed

- No Google Picker removal or scope changes.
- No authentication, authorization, encryption, IndexedDB or synchronization
  semantics changed.
- No new Drive request is made by the More page summary.
- No role selector or client-side authorization bypass was introduced.
- No application-level language/theme/preferences panel currently exists in the
  implementation; this redesign does not invent one. The existing Panchangam
  language control remains on the dedicated Panchangam page.
