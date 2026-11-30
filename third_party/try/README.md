# try (vendored)

`try` lets a command run inside an overlay filesystem so its effects can be inspected
(`try summary DIR`) before being applied (`try -y commit DIR`) or discarded.
SABER installs it into the sandbox image so agents can be constrained to run mutating
commands through it instead of raw bash.

- Upstream: https://github.com/binpash/try
- Version: 0.2.1, commit `833624c956a4f1a990eb3363dafc88b0dc347c16` (2026-10-14)
- Plus local commit `315d9c2` ("Vibecode diff of files"), which adds `try diff DIR` (unified diff of the overlay)
- SHA-256 of `try`: `a2d346a5b88571a6aa6fb7247c67f65e5c5422e6ebdca3479163ee93d0510ccc`
- License: MIT (see `LICENSE` in this directory)

Runtime requirements inside the SABER container (see `TRY_DOCKER_FLAGS` in `sandbox_shell.py`):
`--cap-add SYS_ADMIN`, `--security-opt apparmor=unconfined`, `--security-opt systempaths=unconfined`,
and `/tmp` mounted as a Docker volume so overlay upper directories live on a filesystem with
user xattrs. The image must provide `attr` (for `getfattr`).

SABER patch: when `try` runs as root it skips the user namespace (`unshare --user --map-root-user`),
because a namespace mapping only uid 0 cannot overlay `/etc` (Docker's bind-mounted files make
the overlay fail, leaving an empty `/etc` in the sandbox) and rejects `chown` to other users.

Known quirks: arguments are re-joined without quoting, so pass compound commands via a script
file (`try -N DIR bash DIR.cmd.sh`); `try commit DIR` prompts and defaults to "No" when stdin is
not a TTY, so use `try -y commit DIR`.
