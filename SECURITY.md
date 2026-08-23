# Security policy

## Supported versions

The latest GitHub Release receives security fixes.

## Threat model

TeachGraph is a local compiler. Its trust boundaries are the input JSON file and the CLI
output path. It has no network calls, authentication, database, plugin execution, or
runtime dependencies.

Controls in v0.1:

- input is limited to 2 MiB and decoded as UTF-8;
- duplicate JSON keys and unknown fields fail instead of being silently accepted;
- spec text never becomes a command or generated filename;
- author-controlled text is HTML-escaped and generated HTML contains no JavaScript;
- non-empty output directories are not overwritten;
- CI audits the locked development/build dependencies before release.

Do not compile untrusted material into a directory whose existing contents you are
unwilling to replace in a later manual step. TeachGraph itself refuses a non-empty target.

## Report a vulnerability

Please use the repository's private
[GitHub security advisory](https://github.com/KanadeK/teachgraph/security/advisories/new)
instead of a public issue. Include the affected version, a minimal input, observed output,
and impact. Do not include credentials or private rule material.
