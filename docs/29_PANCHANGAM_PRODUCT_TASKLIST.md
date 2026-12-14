# Panchangam Product Task List

**Status:** MVP implemented; rolling ten-year local reference cache wired; later enhancements pending
**Priority:** P1 after the serverless pilot integration loop  
**Source implementation:** `/home/ganesh/Documents/Research/vakiya_panchangam`  
**Primary source boundary:** curated, versioned Panchangam data; no silent date invention

## Product goal

For a South Indian purohit, Panchangam must answer:

> Which date and time should I offer this family, according to their tradition
> and location—and why?

The system should be an explainable ritual-date and scheduling aid, not a
general astrology dashboard.

## MVP task list

### Tradition and location profiles

- [x] Define a typed Panchangam profile.
- [x] Define city/location, latitude, longitude, and timezone fields.
- [x] Define calculation tradition: `VAKYA` or future `DRIK`.
- [x] Define regional calendar preference: Tamil, Kannada, Telugu, Malayalam.
- [x] Define solar/lunar month convention.
- [x] Define sunrise/sunset source and profile version.
- [x] Define language and transliteration preferences.
- [x] Require the profile when importing or generating Panchangam data.

### Daily Panchangam record

- [x] Model Vara / weekday.
- [x] Model Tithi, including start and end timestamps.
- [x] Model Nakshatra, including start and end timestamps.
- [x] Model Yoga.
- [x] Model Karana.
- [x] Model sunrise, sunset, and the local Panchangam day boundary.
- [x] Preserve source version, profile, import timestamp, and provenance.
- [x] Preserve source warnings and boundary/audit flags.

### Vakya adapter

- [x] Identify the stable Vakya public interface for daily intervals.
- [x] Use `src/engine/vakya-v017.js` through an explicit adapter boundary.
- [x] Use `src/calendar/panchanga-intervals.js` for interval and Amavasya logic.
- [x] Do not copy generated `dist` HTML into the calendar hub.
- [x] Do not modify the Vakya repository as part of calendar-hub work.
- [x] Pin the source revision/version used for an import.
- [x] Add an adapter fixture with demo dates and locations.
- [x] Add protected regression cases from the Vakya repository.
- [x] Produce a normalized export suitable for `PanchangamDates`.
- [x] Validate duplicate Gregorian dates and required provenance before import.

### MVP observances and recurrence inputs

- [x] Support `PANCHANGAM_AMAVASYA`.
- [x] Support `PANCHANGAM_NAKSHATRA`.
- [x] Support `PANCHANGAM_TITHI`.
- [x] Record the matching rule and source condition for every adapter result.
- [x] Record the Gregorian observance date selected by the curated source.
- [x] Never calculate a replacement date in the browser.
- [x] Never silently replace an approved historical occurrence.

### Purohit/client ritual profile

- [x] Link Panchangam requirements to ceremony type.
- [x] Capture family tradition when it affects date selection.
- [x] Capture gotra only when required by the ritual workflow.
- [x] Capture pravara only when required by the ritual workflow.
- [x] Capture Janma Nakshatra and Janma Rashi only when required.
- [x] Capture previous annual observance date for recurring family rituals.
- [x] Avoid collecting a complete horoscope by default.

### Candidate dates and time windows

- [x] Accept requested date range.
- [x] Match ritual type to approved Panchangam conditions.
- [x] Show candidate date and time window.
- [x] Show the reason the candidate matched.
- [x] Show applicable exclusions or warnings.
- [x] Include priest availability and travel buffer when scheduling.
- [x] Keep suggestions non-authoritative until explicitly accepted.

### Daily and ritual windows

- [x] Import or derive profile-approved Rahu Kalam.
- [x] Import or derive profile-approved Yamagandam.
- [x] Import or derive profile-approved Gulika Kalam.
- [x] Add Durmuhurtham only when the selected profile provides the rule.
- [x] Add Varjyam only when the selected profile provides the rule.
- [x] Treat Abhijit and other favorable windows as profile-specific.
- [x] Never label a window universally “auspicious” without an explanation.

### Review, provenance, and safety

- [x] Add Panchangam import preview.
- [x] Add explicit approval before authoritative import.
- [x] Validate adapter-shaped rows in the frontend before an import request.
- [x] Show source version and profile in the review screen.
- [x] Show reason codes for rejected or unresolved matches.
- [x] Add source coverage and horizon checks.
- [x] Add `Series Health` for missing or stale Panchangam coverage.
- [x] Preserve one-off occurrence overrides during regeneration.
- [x] Require reconciliation preview before destructive rule/source changes.
- [x] Add audit records for import, approval, override, and reconciliation.

## Data shape to implement

Each normalized date should be able to explain itself:

```json
{
  "id": "panchangam-date-example",
  "observanceDate": "2027-07-18",
  "locationProfileId": "vakya-thanjavur",
  "calendarTradition": "VAKYA",
  "sourceVersion": "v24.12.0",
  "sourceRevision": "recorded-at-import",
  "tithi": "SHUKLA_PANCHAMI",
  "nakshatra": "ROHINI",
  "yoga": "Demo_SOURCE_VALUE",
  "karana": "Demo_SOURCE_VALUE",
  "sunriseLocal": "06:02",
  "sunsetLocal": "18:48",
  "matchingBasis": "NAKSHATRA_AT_RITUAL_BOUNDARY",
  "sourceRecordReference": "demo-source-row-001",
  "provenanceStatus": "IMPORTED_PENDING_REVIEW",
  "auditFlags": []
}
```

The example values are demo and must not be treated as a real Panchangam
prediction.

## Later enhancements

- [ ] Full Muhurta rule packs for Upanayanam, विवाह, Griha Pravesham,
  Seemantham, Namakaranam, Ayushya Homam, and other ceremony types.
- [ ] Profile-specific festival calendars.
- [ ] Tamil solar month and Sankranti observances.
- [ ] Ekadashi, Pournami, Pradosham, Shashti, and Sankashti rule packs.
- [ ] Mahalaya and annual Shraddha assistance.
- [ ] Multilingual Tamil, Kannada, Telugu, Malayalam, and English display.
- [ ] Candidate comparison and family-facing share view.
- [ ] Additional calculation traditions after explicit source and ADR review.
- [ ] Horoscope or compatibility features only as a separately approved scope.

## Rolling local cache baseline

- [x] Generate a rolling ten-year Vakya reference window for the default
  Thanjavur profile.
- [x] Persist the daily records in the browser's Dexie/IndexedDB cache.
- [x] Compare cached source version and coverage before replacing rows.
- [x] Show first-load progress while the local source window is cached.
- [x] Reuse the cached window on later loads and refresh it when a newer
  deployed source export changes the version or coverage.

The current local reference export covers 2026-12-14 through 2036-12-13.
The browser displays and filters these source-generated rows; it does not
recalculate Panchangam dates independently.

## Exit criteria

The Panchangam phase is complete only when:

- a Vakya source can be imported through a versioned adapter;
- the import is previewable and explicitly approvable;
- Amavasya, Nakshatra, and Tithi records have provenance;
- recurrence generation is idempotent;
- overrides survive regeneration;
- source gaps produce visible Series Health warnings;
- historical completed occurrences are preserved;
- the result is covered by unit, adapter, contract, and integration tests;
- a purohit can understand why a candidate date was selected.

