# Reading a PR with `gh` (`:feedback`, read on demand)

Read this only when a `:feedback` request pastes no threads and the worker may use `gh` (the
contract or the user says so). Copy these reads into the prompt; each is read-only:

- `gh api repos/{owner}/{repo}/pulls/<n>/comments` with `--paginate`: the line threads. Without
  `--paginate` the API stops at 30. Single-quote the path in PowerShell.
- `gh pr view <n> --comments`: the conversation.
- `gh pr checks <n>`: the checks.
- Resolved and outdated state, with this line, copied as is (a line break inside its quotes is
  safe):
  `gh api graphql --paginate -F owner='{owner}' -F name='{repo}' -F n=<n> -f query='query($owner:String!,$name:String!,$n:Int!,$endCursor:String){repository(owner:$owner,name:$name){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){pageInfo{hasNextPage endCursor}nodes{isResolved isOutdated path line comments(first:20){nodes{author{login}body}}}}}}}'`
