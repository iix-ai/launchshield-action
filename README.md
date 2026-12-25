# LaunchShield GitHub Action

[![GitHub Marketplace](https://img.shields.io/badge/GitHub%20Marketplace-LaunchShield%20Audit-2ea44f?logo=github)](https://github.com/marketplace/actions/launchshield-pre-launch-audit)

Run **25 deterministic pre-launch checks** on every deployment or pull request preview URL — zero LLM latency, zero API keys required for public scans.

Catches issues before users, Stripe/Creem reviewers, or security scanners do:
- **Vibe-Code Security & Leak Guard**: exposed `/.env`, `/.git/HEAD`, leaked client-side keys, missing CSP / HSTS / `X-Frame-Options` / `X-Content-Type-Options`
- **Stripe & Creem Merchant-of-Record Approval**: `/privacy`, `/terms`, `/refund`, visible support contact, pricing clarity
- **EU EAA / WCAG Accessibility**: `<html lang>`, unique `<h1>`, image `alt` coverage, skip links, viewport zoom
- **AI Search (GEO) & SEO Readiness**: `/llms.txt`, `/robots.txt`, `/sitemap.xml`, canonical tags, OpenGraph & JSON-LD

## Quick Start

```yaml
name: LaunchShield Pre-Launch Gate
on:
  deployment_status:
  workflow_dispatch:

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - name: Run LaunchShield 25-Point Audit
        id: shield
        uses: iix-ai/launchshield-action@v1
        with:
          url: 'https://your-production-domain.com'
          min-score: '80'
          fail-on-secrets: 'true'

      - name: Print Report URL
        run: echo "Score ${{ steps.shield.outputs.score }}/100 — ${{ steps.shield.outputs.report-url }}"
```

## Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `url` | Yes | — | Public production or preview URL to audit |
| `min-score` | No | `70` | Minimum score (`0-100`) to pass CI |
| `fail-on-secrets` | No | `true` | Fail CI if `.env`, `.git/HEAD`, or exposed client secrets are detected |
| `api-base` | No | `https://audit.ii-x.com` | LaunchShield API base URL |

## Outputs

| Output | Description |
|---|---|
| `score` | Audit score (`0-100`) |
| `grade` | Letter grade (`A` to `F`) |
| `report-url` | Shareable LaunchShield report card URL |
| `failed-count` | Number of `FAIL` checks |

## Links

- **Live Web Scanner**: [https://audit.ii-x.com](https://audit.ii-x.com)
- **MCP Server (Claude / Cursor)**: [iix-ai/launchshield-mcp](https://github.com/iix-ai/launchshield-mcp)
- **License**: MIT
