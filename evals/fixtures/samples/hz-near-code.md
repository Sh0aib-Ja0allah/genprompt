Applied to docs/setup.md and verified.

````text
---
title: Setting up Fernlog
owner: platform team
---

# Setting up Fernlog

Fernlog is a logging agent: it collects log lines on each host and sends them to your log service.

## Install

Install the agent with:

```sh
curl -fsSL https://example.org/fernlog/install.sh | sh
fernlog --version
```

The agent reads its settings from `/etc/fernlog/config.yaml`, so the setup is the same across hosts.

## Configure

| Setting | Default | Meaning |
|---------|---------|---------|
| `flush_interval` | 5s | how often buffered lines are sent |
| `max_batch` | 500 | lines per request |

Set the endpoint before you start the service:

```yaml
endpoint: https://logs.example.org/v1/ingest
```

See the [troubleshooting guide](troubleshooting.md) for common errors. The agent needs port 8443 open.
````
