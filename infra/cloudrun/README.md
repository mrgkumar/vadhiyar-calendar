# Cloud Run deployment scaffold

Phase 0B deployment is not yet verified. The eventual deployment must use Python 3.12, one Cloud Run instance, concurrency 1, one worker, Secret Manager-backed configuration, and a dedicated least-privilege service account.

Required smoke command after external setup:

```bash
gcloud run deploy vadhiyar-calendar-api --source backend --region REGION --max 1 --concurrency 1
curl -fsS https://api.example.in/api/v1/health/live
```
