<div align="center">

<img src="./assets/darkmatter-hero.png" alt="Darkmatter — Official Verified Releases by Decapod Labs" width="100%" />

<br />
<br />

[![Latest Release](https://img.shields.io/github/v/release/DecapodLabs/darkmatter-releases?style=for-the-badge&color=38bdf8&labelColor=09090b&label=Latest%20Release)](https://github.com/DecapodLabs/darkmatter-releases/releases/latest)
[![Pre-Releases](https://img.shields.io/github/v/release/DecapodLabs/darkmatter-releases?include_prereleases&style=for-the-badge&color=27272a&labelColor=09090b&label=RC%20Channel)](https://github.com/DecapodLabs/darkmatter-releases/releases)
[![Homebrew Tap](https://img.shields.io/badge/Homebrew-decapodlabs%2Ftap-38bdf8?style=for-the-badge&labelColor=09090b)](https://github.com/DecapodLabs/homebrew-tap)
[![Zero Telemetry](https://img.shields.io/badge/Telemetry-Zero-27272a?style=for-the-badge&labelColor=09090b)](#local-first-by-default-cloud-when-you-choose)
[![Cloud Observatory](https://img.shields.io/badge/Web-decapodlabs.ai%2Fdarkmatter-f05b37?style=for-the-badge&labelColor=09090b)](https://decapodlabs.ai/darkmatter/)

<br />

**Official binary-only release distribution, verified component bundles, and SHA-256 checksums for [Darkmatter](https://decapodlabs.ai/darkmatter/) — Know your software.**

[![Watch Twelve Frames — an engineer inside the architecture of the film](https://decapodlabs.ai/assets/darkmatter-v5.0.0.webp)](https://decapodlabs.ai/#darkmatter-film)

**[Watch Darkmatter v5.0.0 with sound](https://decapodlabs.ai/#darkmatter-film)** · [Open the interactive mesh](https://decapodlabs.ai/darkmatter/)

[Quick Install](#-quick-install) &nbsp;·&nbsp;
[Bundled Runtimes](#-whats-inside-every-bundle) &nbsp;·&nbsp;
[Spatial Lenses](#-seven-lenses-one-governing-truth) &nbsp;·&nbsp;
[Architecture](#-one-kernel-architecture) &nbsp;·&nbsp;
[Verify Integrity](#-verify-release-integrity) &nbsp;·&nbsp;
[Ecosystem](#-decapodlabs-ecosystem)

</div>

---

## ⚡ Quick Install

### macOS via Homebrew *(recommended)*

```bash
brew install decapodlabs/tap/darkmatter && darkmatter
```

Upgrade an existing installation:

```bash
brew update && brew upgrade decapodlabs/tap/darkmatter
```

Inspect bundled runtime provenance at any time:

```bash
darkmatter --version
darkmatter components --json
```

### Direct Binary Download

1. Grab the archive, `SHA256SUMS`, and `release-manifest.json` from the [**Releases**](https://github.com/DecapodLabs/darkmatter-releases/releases) page.
2. Verify the download before running:

```bash
shasum -a 256 -c SHA256SUMS
tar -xzf darkmatter_*_darwin_arm64.tar.gz
./darkmatter --version
./darkmatter components --json
```

### Platform Availability & Signing

| Target | Status | Artifacts & Signing Notes |
| :--- | :--- | :--- |
| **macOS 14 (Sonoma)+ Apple Silicon (`darwin/arm64`)** | **Published & verified baseline** | Prebuilt archive (`darkmatter`, `Darkmatter.app`, `THIRD_PARTY_NOTICES.md`), `SHA256SUMS`, and `release-manifest.json`. Currently **ad-hoc signed** (not yet Developer ID signed or Apple notarized). |
| **macOS Intel (`darwin/amd64`)** | **Not yet published** | Blocked on dedicated Intel macOS CI/release qualification. No placeholder checksums or unqualified archives are published. |
| **Linux (`linux/amd64`, `linux/arm64`)** | **Not yet published** | Blocked on dedicated Linux CI/release qualification. No placeholder checksums or unqualified archives are published. |

---

## 📦 What's Inside Every Bundle

Every Darkmatter release archive is a self-contained, reproducible package with cryptographically verified component provenance (`darkmatter.bundle.v1`) and `THIRD_PARTY_NOTICES.md`.

| Component | Role | Verification |
| :--- | :--- | :--- |
| **`darkmatter`** | Local loopback spatial observatory & desktop host | Archive `SHA256SUMS` |
| **`pincher`** | Governed agent execution host (`pincher.host.v1`) | Embedded manifest SHA-256 verified before execution |
| **`amnion`** | Receipt-backed contextual interaction & projection client | Embedded manifest SHA-256 verified before execution |
| **`decapod`** | Single-kernel governance & proof authority | Embedded manifest SHA-256 verified before execution |

> **Bundled vs. globally installed commands:** Darkmatter extracts its version-pinned `pincher`, `amnion`, and `decapod` binaries into a version-keyed user cache after SHA-256 verification and never silently falls back to unverified binaries on your `PATH`. Installing Darkmatter does **not** install or overwrite standalone `decapod`, `pincher`, or `amnion` commands on your global `PATH`; each remains independently installable under its own MIT license, and external agent CLIs are qualified separately.

---

## 🔭 Seven Lenses, One Governing Truth

Darkmatter projects real repository-owned Decapod state and Git structure into one coherent analytical instrument — distinguishing **verified proof** from **claimed-only assertions**, **active custody** from **stale leases**, and **authoritative records** from **advisory memory**.

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🌐 Manifold</h3>
      Spatially continuous software architecture across six engineering strata, temporal perspectives (<code>accepted</code>, <code>emerging</code>, <code>proposed</code>), and causal edge inspection.
    </td>
    <td width="50%" valign="top">
      <h3>🧬 Evolution</h3>
      Semantic-zoom Evolution Canvas surfacing gravity wells, custody tethers, proof phases, and candidate-scoped verification capsules.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>📋 Work</h3>
      Empirical task board separating Open, Active Lease, Claimed / Blocked, and Verified Done states strictly from canonical records.
    </td>
    <td width="50%" valign="top">
      <h3>📈 Pulse</h3>
      Ordered event stream, velocity readback, and sequence time-travel scrubber bound to repository-local event streams.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🗺️ Topology</h3>
      Accepted repository base, isolated worktree custody bindings, task dependency DAG, and required proof gates.
    </td>
    <td width="50%" valign="top">
      <h3>🛡️ Proofs &amp; Context</h3>
      Candidate-bound validation receipts alongside institutional memory — commitments, accepted decisions, obligations, and observations.
    </td>
  </tr>
</table>

Multi-repository **Horizon** mode aggregates posture across your workspace estate while preserving exact per-repository identity and isolation.

---

## 🏛️ One-Kernel Architecture

<div align="center">
  <img src="./assets/darkmatter-architecture.svg" alt="Darkmatter Single-Kernel Architecture: Humans Decide, Agents Execute, Decapod Adjudicates" width="100%" />
</div>

<br />

- **Single kernel, zero competing policy engines:** Only [Decapod](https://github.com/DecapodLabs/decapod) adjudicates governance, custody, and proof. Darkmatter presents authoritative observations and routes real human decisions without ever conferring authority from UI state.
- **Humans operate the software; agents operate Decapod:** You provide intent, judgment, and independently authenticated decisions. Agents handle session acquisition, workspace isolation, recovery, and proof execution.
- **Repository-owned state:** Governing state lives with your repositories — never locked inside a proprietary UI cache.

---

## 🔒 Local-First by Default. Cloud When You Choose.

- **Local-only out of the box:** Requires no separate toolchain and no mandatory Cloud account, binds strictly to `127.0.0.1` loopback, reads local repositories without mutating them, and emits **zero telemetry, zero analytics, and zero third-party CDN requests**.
- **Optional Cloud Observatory:** Access hosted read-only team observability and authenticated Cloud consent at [**decapodlabs.ai/darkmatter/**](https://decapodlabs.ai/darkmatter/) only when you explicitly opt in; hosted entitlements and external provider credentials are separate from local installation. Local repositories stay local unless you choose otherwise.
- **The right to leave:** Changing AI providers should leave you able to inspect what changed, who recorded it, and which checks passed, and the same standard applies to leaving Darkmatter itself. Ordinary Git history, committed `.decapod/governance.json` records, and living specifications stay in your repository and remain readable with plain `git` and `jq` without Darkmatter. Provider chat transcripts, live agent sessions, uncommitted workspace edits, local credentials, and hosted-only history do not transfer automatically, and viewing a record never transfers write authority. Read [The right to leave](https://decapodlabs.ai/#right-to-leave), the [documentation guide](https://decapodlabs.ai/docs/#right-to-leave), and [hosted export and retention limits](https://decapodlabs.ai/trust/#procurement-data).

---

## 🔐 Verify Release Integrity

Verify every [Darkmatter](https://decapodlabs.ai/darkmatter/) binary release by checking `SHA256SUMS` against the downloaded archive, inspecting `release-manifest.json` (`darkmatter.release.v1`), and running `darkmatter components --json` to confirm bundled runtime digests.

Every release includes:
- Platform release archive(s) (`darkmatter_<version>_<os>_<arch>.tar.gz`) containing `darkmatter`, `Darkmatter.app`, and `THIRD_PARTY_NOTICES.md`
- `SHA256SUMS` covering every published archive
- `release-manifest.json` (`darkmatter.release.v1`) recording the archive SHA-256, `bundle_manifest_digest`, and pinned component versions, commits, SHA-256 digests, and licenses
- Embedded verifiable runtime manifest inspected via `darkmatter components --json` (`darkmatter.bundle.v1`)

```bash
# Verify downloaded tarball integrity
shasum -a 256 -c SHA256SUMS

# Confirm bundled runtime hashes match upstream releases
darkmatter components --json

# Run reproducible local contextual-interaction qualification against synthetic fixtures (macOS arm64)
python3 scripts/qualify-contextual-interaction.py --version 5.2.10
```

Latest packaged qualification report (exact checksums, observed capabilities, and explicit limitations): [`qualifications/v5.2.10-contextual-interaction.md`](./qualifications/v5.2.10-contextual-interaction.md).

> **Release channels:** Stable releases are tagged `vX.Y.Z` (tracked by [`DecapodLabs/homebrew-tap`](https://github.com/DecapodLabs/homebrew-tap)). Release candidates are tagged `vX.Y.Z-rc.N` as GitHub Pre-releases for independent qualification before promotion.

---

## 🦀 DecapodLabs Ecosystem

| Project | Purpose |
| :--- | :--- |
| [**`DecapodLabs/decapod`**](https://github.com/DecapodLabs/decapod) | Open-source governance kernel — Intent, Custody, Trajectory, Proof |
| [**`DecapodLabs/pincher`**](https://github.com/DecapodLabs/pincher) | Governed agent execution host (`pincher.host.v1`) |
| [**`DecapodLabs/amnion`**](https://github.com/DecapodLabs/amnion) | Calm terminal projection & receipt-backed interaction client |
| [**`DecapodLabs/dactyl`**](https://github.com/DecapodLabs/dactyl) | Deterministic local & hosted storage transport connector |
| [**`DecapodLabs/homebrew-tap`**](https://github.com/DecapodLabs/homebrew-tap) | Official Homebrew tap (`brew install decapodlabs/tap/darkmatter`) |
| [**`decapodlabs.ai/darkmatter/`**](https://decapodlabs.ai/darkmatter/) | Hosted Darkmatter Cloud web observatory |

---

<div align="center">
  <sub>The public client is MIT-licensed. For older binaries, consult the terms for that release. Open-source bundled components remain under their respective licenses (see <code>THIRD_PARTY_NOTICES.md</code> inside every archive).</sub>
</div>
