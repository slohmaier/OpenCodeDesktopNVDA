# NVDA Add-on Store submission

Submission to the NVDA Add-on Store is done personally by the maintainer only.
The assistant must not open issues or pull requests, send email, or contact
NV Access or NVDA maintainers. Automated agents prepare the packet; the
maintainer reviews and submits it.

## Submission form

The NVDA Add-on Store registration uses the GitHub issue form in
`nvaccess/addon-datastore`:

https://github.com/nvaccess/addon-datastore/issues/new?template=registerAddon.yml

The first submission of an add-on requires manual approval of the submitter,
which can take up to two weeks. Later versions use the same form.

## Per-version packet

Each release has a packet in this directory with the exact form values, the
verified direct download URL and the SHA256 checksum:

- `0.1.0.md` - initial release OpenCodeDesktopNVDA, tag `v0.1.0`, superseded
  and never submitted
- `0.2.0.md` - OpenCodeDesktopNVDA with unique app module and global plugin
  alias, tag `v0.2.0`, store registration packet pending the maintainer's
  GitHub release

## Release checklist

1. Update the version and changelog in `buildVars.py`, `readme.md` and
   `TASKS.md`.
2. Run `python -m pytest tests -q` and build a clean package with `scons`.
3. Commit, push and create the GitHub release with tag `v<version>` and the
   `.nvda-addon` asset.
4. Verify the release asset URL downloads directly with HTTP 200 and matches
   the recorded SHA256 checksum.
5. Create the submission packet for the new version.
6. The maintainer submits the registration form personally.

Do not replace a published release asset; GitHub releases are immutable for
the Add-on Store. Publish a new version instead.
