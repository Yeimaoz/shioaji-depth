# Changelog

## 0.1.4 (unreleased)

### Fixed

- Contract resolution works on shioaji 1.7 and later. From 1.7 the contract
  groups are typed views whose attribute access raises `KeyError` for an
  unknown name. The previous code probed groups with `hasattr`, which only
  swallows `AttributeError`, so resolving a contract could raise `KeyError`.
- Rows that arrive while a flush is writing are no longer lost. The buffer is
  now swapped out under a lock before the write, and unwritten rows are put
  back ahead of newer ones.

### Changed

- **Behaviour change:** credentials are read from explicit arguments, then
  environment variables, then `~/.shioaji/.env`. A project-local `.env` is no
  longer read, and nothing is loaded when the package is imported.
- `login()` no longer copies the contents of a `.env` file into
  `os.environ`.
- `DepthRecorder._flush` replaces the buffer dict on every flush instead of
  mutating it in place.

### Added

- Public API for what subclasses previously reached into:
  `MAX_BUFFER`, `FUT_SHORTCODE_MAP`, `DepthRecorder.take_buffer()` and
  `DepthRecorder.pending_rows()`. The underscore names `_MAX_BUFFER` and
  `_FUT_SHORTCODE_MAP` remain as aliases.
- CI runs the test suite on push and pull request.

## 0.1.3

- Require shioaji 1.5.3 or later.
