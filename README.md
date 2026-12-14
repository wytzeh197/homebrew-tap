# Gyro Homebrew tap

Install the Gyro CLI on macOS (Apple Silicon or Intel):

```sh
brew install wytzeh197/tap/gyro
gyro --version
```

Update with `brew update && brew upgrade gyro`. For the desktop app, get the signed DMG at [usegyro.io](https://usegyro.io/install/).

The tap checks twice an hour for GitHub's latest stable [Gyro release](https://github.com/wytzeh197/Gyro/releases). It updates only after the upstream Homebrew validation workflow passes for that tag and the published Formula and archive checksums match. Updates use the tap's GitHub Actions token; no separate token or secret is needed.

Maintainers can run **Sync Gyro Formula** manually in this repository's Actions tab. Enable its smoke test to verify the public install on both Mac architectures.
