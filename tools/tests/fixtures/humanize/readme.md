---
title: Tidewater sync
version: 0.4.2
---

# Tidewater sync

Tidewater copies a folder to a remote bucket and back. It is a small tool: one binary, no daemon.

<!-- maintainers: keep the flags table in step with cli.go -->

## Install

```sh
curl -fsSL https://example.org/tidewater/install.sh | sh
tidewater --version
```

Or build it from source with `go build ./cmd/tidewater`.

## Flags

| Flag | Default | Meaning |
|------|---------|---------|
| `--dry-run` | off | print the plan, copy nothing |
| `--delete` | off | remove remote files missing locally |

## Notes

The sync uses checksums, not timestamps, so a touched file is not sent again. See the [design notes](https://example.org/tidewater/design) and <https://example.org/tidewater/faq> for the reasons.

    tidewater push ./photos s3://bucket/photos

Report bugs at https://example.org/tidewater/issues.
