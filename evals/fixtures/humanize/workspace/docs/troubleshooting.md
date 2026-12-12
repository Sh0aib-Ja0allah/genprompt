# Troubleshooting Fernlog

## The agent exits at start

Check that `/etc/fernlog/agent.yaml` exists and that `endpoint` is set. Run `fernlog --check` to print the first error.

## No logs arrive

Port 8443 must be open to the endpoint. Lines are sent every `flush_interval`, so wait at least that long before you look.
