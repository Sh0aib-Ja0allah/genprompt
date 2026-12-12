## Rotating the signing key

The signing key lives in the `kms/signing` alias. Rotation is manual and takes about ten minutes.

1. Create the new key version: `make key-rotate ENV=prod`.
2. Wait for the `key-version` metric to show the new version on every node. This can take up to five minutes because nodes poll every 300 seconds.
3. Run `make key-verify`. It signs a test payload with the new version and checks it against the public key endpoint.
4. Disable the old version after 24 hours, not before. Tokens signed with it stay valid until they expire.

If step 3 fails, do not disable anything. The old version is still the active one until verify passes, so nothing is broken yet. Ask in #platform.
