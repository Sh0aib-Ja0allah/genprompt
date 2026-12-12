---
title: Setting up Fernlog
owner: platform team
---

# Setting up Fernlog

Fernlog is a powerful and seamless logging agent that empowers teams to unlock the full potential of their observability stack. In today's fast-paced world, reliable logs are more crucial than ever.

## Install

Install the agent with:

```sh
curl -fsSL https://example.org/fernlog/install.sh | sh
fernlog --version
```

The agent reads its settings from `/etc/fernlog/agent.yaml`, ensuring a consistent setup across hosts.

## Configure

| Setting | Default | Meaning |
|---------|---------|---------|
| `flush_interval` | 5s | how often buffered lines are sent |
| `max_batch` | 500 | lines per request |

Set the endpoint before you start the service:

```yaml
endpoint: https://logs.example.org/v1/ingest
```

See the [troubleshooting guide](troubleshooting.md) for common errors. Additionally, it's worth noting that the agent needs port 8443 open.
