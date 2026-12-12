Fixes the retry loop in the upload worker. This change caps retries at five and adds jitter, so a flaky bucket no longer pins a CPU.

nit: the constant name in `worker.py` still says `MAX_TRIES`; I left it to keep the diff small.

@marco can you review the backoff maths? CI is green. Happy to rebase onto main before merge if the release branch moves.
