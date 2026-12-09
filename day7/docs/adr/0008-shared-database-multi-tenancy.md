# ADR 8: Shared database with tenant filtering now, RLS or isolated DB later
Status: accepted

## Context
Multiple organisations share one server and small team budget, yet no data, search hit, or cached answer may ever cross organisations.

## Options
One database per customer; shared SQLite database filtered by `tenant_id` in repository code; shared PostgreSQL database with Row Level Security (RLS).

## Decision
Use one shared SQLite database where every business query in `app/repo.py` and every cache key includes `tenant_id`, verified by automated cross-tenant tests; move to PostgreSQL RLS when leaving SQLite.

## Consequences
Avoids managing, migrating, and backing up N separate SQLite files and keeps zero-server laptop setup simple. The strongest objection—that a single missing `WHERE` clause could leak another customer's data—is mitigated by centralizing all SQL in `app/repo.py`, keying caches by `tenant_id`, and testing cross-tenant isolation (`NFR-SEC-02`), though database-enforced isolation waits until PostgreSQL RLS is active.

## Revisit when
An enterprise customer requires physical isolation, separate encryption keys, or a dedicated region, a noisy tenant degrades others' latency, or the app moves to PostgreSQL with RLS.
