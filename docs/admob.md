# AdMob ID synchronization

Create apps and ad units in AdMob console first. Use the official read-only API with OAuth scope https://www.googleapis.com/auth/admob.readonly. Enable AdMob API in Google Cloud, create an OAuth client, and obtain an offline refresh token from the account with AdMob access. Register ADMOB_CLIENT_ID, ADMOB_CLIENT_SECRET, ADMOB_REFRESH_TOKEN and ADMOB_PUBLISHER_ID (pub-...) as GitHub secrets (publisher ID may instead be a variable in your own workflow). Never paste tokens into chat or commit them.

Example spec:
```json
{"android":{"store_id":"com.example.app","units":{"stats":{"name":"stats_banner","format":"BANNER"}}},"ios":{"store_id":"123456789","units":{"stats":{"name":"stats_banner","format":"BANNER"}}}}
```
iOS store_id is the numeric App Store ID, not the bundle identifier. For unlinked apps use explicit app_id instead of store_id. Android uses the Play package identifier for linked apps.

Run python scripts/admob/sync.py --spec path/to/spec.json --output generated/admob.json with the four environment variables. Missing/ambiguous IDs fail closed. Formats include BANNER, INTERSTITIAL and REWARDED. The reusable workflow returns a configuration artifact; consume it in a dependent build job. Use a trusted ref and pass secrets explicitly. Do not grant secrets to untrusted PR code.

The generated configuration is platform-neutral. Native SDK integration, UMP/ATT, test IDs, release validation and placement policy remain responsibilities of the consuming app. Do not use production ads during development. New resource creation is intentionally manual pending verification of API write access. No persistent server is needed.
