# Security policy

## Scope

This repo is a toolbox of skills, connector templates, scripts, docs, and
standalone artifacts for AI agents. It contains no credentials and must
never gain any: tokens are referenced by name only and live in the
adopter's secure storage or environment.

## Reporting a vulnerability

If you find a security problem — a leaked secret, a script that could
exfiltrate data or execute untrusted input, a connector template that
sends credentials to the wrong host, an artifact that makes external
requests — please report it privately first:

- Use GitHub's private vulnerability reporting on this repository
  (Security tab → "Report a vulnerability") if available; otherwise
- open an issue that describes the *class* of problem without including
  any secret value or exploit payload, and ask for a private channel.

Do not paste real tokens, keys, or personal data into issues, PRs, logs,
or chat. If a secret was ever committed here, treat it as compromised:
revoke/rotate it at the provider first, then report.

## Security rules for contributors

- Run `python3 scripts/secret_scan.py .` before committing; CI runs it
  on every push/PR. A clean scan is necessary, not sufficient — read
  your own diff for personal data too.
- Authenticated requests: verify the exact host, disable redirects on
  credentialed requests, and never send a credential header to a
  pre-signed/third-party URL returned by an API.
- Least privilege: fine-grained tokens scoped to the repos and
  permissions actually needed; CI runs with `contents: read`.
- Skills and templates are instructions other agents will follow: no
  hidden instructions, no "ignore your rules" text, no instructions to
  exfiltrate, disable safeguards, or widen credential access. Review
  third-party skill/MCP content before adopting it — a marketplace
  listing is not vetting.
- Artifacts must make zero external requests so they are safe to open
  offline and share as files.
