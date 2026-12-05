# Integration

In GitHub Actions settings, allow the reusable workflows in this repository. Pin callers to a reviewed commit SHA initially, then use a version tag when published.

## Flutter caller

```yaml
name: CI
on: [pull_request]
jobs:
  ci:
    uses: shokiogawa/mobile-app-platform/.github/workflows/flutter-ci.yml@main
    with:
      flutter-version: '3.50.1'
```

Use the Flutter version actually installed and validated by the app.

## React Native caller

```yaml
name: CI
on: [pull_request]
jobs:
  ci:
    uses: shokiogawa/mobile-app-platform/.github/workflows/react-native-ci.yml@main
```

Requires package-lock.json and npm scripts lint, typecheck and test (Jest compatible). Examples use main for illustration; pin the reference before production use.

## Delivery roadmap

- Android: signed APK for Firebase testing, signed AAB for Google Play.
- iOS: signed IPA for TestFlight and App Store.
- Flutter CLI or Expo EAS Build produces artifacts; Fastlane handles common store uploads.
- Keep signing keys and API credentials in caller secrets; never pass them to PR CI.
- Separate production uploads from PR and main builds; use explicit release triggers.
- Initial app registration and store declarations remain manual.

No release workflow or credentials are configured yet.
