# Security Policy

## Reporting a vulnerability

If you find a security issue, please do not open a public issue. Instead, email
the maintainer (see the GitHub profile) with details and steps to reproduce.

## Scope

- The local HTTPS recording server binds to the LAN (`0.0.0.0`) on purpose, so
  phones on the same network can reach it. It uses a self-signed certificate.
- Do not expose port 8443 to the public internet.
- Uploaded recordings are stored under `%LOCALAPPDATA%\SazePulse\pulse-phone.csv`.