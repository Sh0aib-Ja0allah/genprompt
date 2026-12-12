## Configuration

The server reads `config/app.toml` at start-up. Set `port` to change the listening port and `workers` to change the pool size; both default to values that suit a small VM.

To deploy a new version, build the image and push it:

```sh
docker build -t ledger-api:1.8.0 .
docker push registry.local/ledger-api:1.8.0
```

If the health check fails, run `ledger-api --check` on the host and read the log at `/var/log/ledger/api.log`. The CLI exits 2 on a bad config file.
