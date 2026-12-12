# quillmark

Search and tag Markdown notes from the command line.

## Install

```bash
pip install quillmark==2.3.1
```

Python 3.9 or newer. On Windows, run it from Git Bash or PowerShell; `cmd.exe` mangles the glob patterns.

## Use

`qm find "budget"` searches every `.md` file under the current folder. Add `--tag work` to limit it to notes tagged `work`. Results are sorted by modification time, newest first.

The index lives in `.quillmark/index.db`. Delete that folder if search starts returning stale results; the next run rebuilds it, which takes a few seconds per thousand notes.

## Limits

It reads UTF-8 only. Files over 5 MB are skipped with a warning, because the parser holds the whole file in memory. Front matter is read for tags but not searched.

## License

MIT. See [LICENSE](https://example.org/tidewater/LICENSE).
