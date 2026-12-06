# Shared AI asset intake

The uploader accepts a local file or an approved HTTPS provider URL and sends it to an existing application Drive folder. No runtime API calls, server, or provider-specific credentials are required for local files. This is an operator CLI, not a hosted upload endpoint.

## Setup
Install Python 3.12 and google-api-python-client, google-auth. Configure Application Default Credentials with Drive write access to the intended folder. Use user OAuth for My Drive or a dedicated service account with access to a shared drive; service accounts cannot own My Drive files. Keep the existing sync service account read-only. Never commit credentials or signed URLs. Do not use untrusted runners or PR code.

The root must already contain the category folder (images, bgm, ambient, videos).

## Examples
Local:
```sh
python scripts/assets/upload.py --root-folder "$DRIVE_ROOT" --kind bgm --name river.mp3 --file ./river.mp3
```

Provider URL: supply ASSET_URL securely in the process environment, not as a command-line argument, workflow dispatch input or repository file.
```sh
python scripts/assets/upload.py --root-folder "$DRIVE_ROOT" --kind bgm --name river.mp3 --url-env ASSET_URL --allow-host elevenlabsusercontent.com
```
Use only trusted provider hosts; redirects are rejected. Files are limited to 200 MiB, names and extensions are validated, identical existing files are skipped, and same-stem collisions are rejected. Run one uploader at a time per destination; Drive does not enforce unique names. Content authenticity and media decoding are not verified by the uploader; review generated media before approval and use the existing conversion workflow to validate decoding.

After upload, run the application's Sync Drive assets workflow and open a dev-to-main PR; CI must pass. The uploader does not automatically trigger workflows, merge PRs or transfer bytes directly from ChatGPT/ElevenLabs connector responses. A trusted runner or operator must supply the source and credentials. The shared sync workflow remains unchanged.

## GitHub Actions runner

The reusable workflow upload-ai-asset.yml accepts root-folder, kind, name, source-host and a reviewed immutable platform-ref. Supply DRIVE_UPLOAD_ADC_JSON and ASSET_SOURCE_URL as caller secrets, never workflow dispatch text inputs. ADC can be an authorized-user credential with Drive write scope, or a dedicated shared-drive service account. Use trusted manually dispatched caller workflows only. Keep caller and platform refs reviewed; never grant upload secrets to pull request code. Remove or rotate the short-lived source URL secret after use. The existing sync reader secret stays unchanged. This workflow uploads one approved asset per run; trigger the existing sync after successful upload. Connector limitations currently prevent automatic secret registration and workflow dispatch from chat. Do not expose signed URLs in repository files or job inputs. Local source files still use the CLI.
