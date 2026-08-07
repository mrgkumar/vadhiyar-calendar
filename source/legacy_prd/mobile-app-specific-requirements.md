# Mobile App Specific Requirements

## Project-Type Overview

vadhiyar_proj is a mobile-first coordination product designed for real-world smartphone use by a lead purohit and collaborating purohits. For MVP, it should be treated as a mobile application in terms of user behavior and interaction design, but not as a native iOS or Android app. The intended delivery model is a cross-platform AppSheet-based experience that works well on phones while keeping implementation speed, maintenance effort, and rollout complexity low.

## Technical Architecture Considerations

The technical approach should optimize for practical field usage rather than deep native-device customization. The product must open quickly, surface the most important work immediately, and support fast transitions between viewing schedules, checking event details, updating assignments, and launching communication. The architecture should favor configuration simplicity, shared data consistency, and maintainability across AppSheet, Google Sheets, Google Calendar, and Google Forms.

The MVP should not depend on full offline-first support, but workflows should still be resilient to temporary connectivity issues. That means keeping forms concise, reducing unnecessary steps, and avoiding interaction patterns that collapse if a user is briefly interrupted or working in inconsistent network conditions.

## Platform Requirements

- The MVP should support smartphone-first usage across Android and iPhone, with web access available where useful.
- Cross-platform consistency is preferred over platform-specific customization.
- The product should be optimized for the most frequent operational actions: viewing today’s work, viewing this week’s work, searching records, updating assignments, and launching communication.
- The experience should remain understandable and usable for non-technical users without training-heavy workflows.

## Device Permissions and Features

- The MVP should minimize dependence on advanced device permissions.
- Core utility should rely on lightweight native-adjacent actions such as tap-to-call, WhatsApp launch, email launch, and opening map links.
- Native-only features such as deep sensor access, complex background processing, or advanced push infrastructure should be deferred unless clearly validated as essential.

## Offline Mode

- Full offline-first operation is not required for MVP.
- The product should assume normal network availability for core workflows, while minimizing friction when users experience temporary weak connectivity.
- If field validation shows that connectivity is a recurring operational blocker, offline support or partial offline patterns can become a post-MVP requirement.

## Push Strategy

- Custom push notification infrastructure is not required for MVP.
- Reminder behavior should rely primarily on Google Calendar and its existing scheduling capabilities.
- Additional notification mechanisms should be considered only if actual usage shows calendar-based reminders are insufficient for operational reliability.

## Store Compliance

- Native app-store distribution is not a requirement for MVP.
- The preferred deployment path is whichever approach enables the fastest, lowest-friction adoption for target users.
- If a later phase moves toward native distribution, app-store policy and platform-compliance requirements should be evaluated then.

## Implementation Considerations

The product should feel like a dependable field coordination tool rather than a generic business application. That means short forms, glanceable screens, minimal navigation depth, and strong prioritization of what matters now. Mobile-first success depends less on platform branding and more on whether users can complete key coordination tasks quickly, confidently, and repeatedly under real working conditions.
