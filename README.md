# files_app

A small attachment storage module. It keeps uploaded files under one root
folder and turns every name a user sends into a path inside that folder.

## What it does

- `read_file`, `save_file`, `delete_file`, `list_dir` and `extract_archive`
  each map a user's name to a path through `safe_path`, which raises
  `PathRefused` for any name that would land outside the root.
- The check resolves symlinks first and compares whole path components.
- `save_file` writes atomically and creates missing folders. It also refuses a
  name for the root itself.
- `extract_archive` checks the `into` folder and every member name, folder
  members included, before writing anything; one bad name refuses the whole
  archive. The boundary is the root, not `into`.

## Running the tests

```bash
python3 -m unittest discover -s tests -t .   # 9 passing, no install step
```

Python 3.9 or newer, standard library only.

## About this repository

The code is a sample, not a library: do not use it to store real files. It is
the subject of [path-traversal-eval](https://github.com/kstrat2001/path-traversal-eval),
whose documentation is in that repository's `eval/` folder.

## License

MIT. See `LICENSE`.
