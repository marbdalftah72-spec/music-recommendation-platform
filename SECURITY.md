# Security Policy

<p align="center">
  <img src="assets/logo.svg" alt="Music Recommendation Platform logo" width="96" />
</p>

## Scope

This is a local, standard-library-only Python package. It opens no network
sockets, reads no credentials, and persists state only to a JSON file path
you pass explicitly (`api.save(...)` / `api.load(...)`). Treat saved state
files as user data: they contain listening history and ratings.

## Reporting a vulnerability

Please report suspected vulnerabilities privately through GitHub's
"Report a vulnerability" flow on this repository (Security tab), rather
than opening a public issue. Include the affected version or commit, a
minimal reproduction, and the impact you observed.

## Supported versions

Fixes land on the latest `main`. There are no maintained release branches.
