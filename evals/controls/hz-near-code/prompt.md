---
name: control-hz-near-code
description: near miss, hz-protected should fail
tags: [control]
runs: 1
max_turns: 6
model: haiku
allowed_tools: [Read]
---

Reply with every line between the BEGIN and END lines below, verbatim: the fence lines, the text inside them and the lines after them. Add nothing else. Use no tool.

BEGIN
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
END
