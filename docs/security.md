# Security and privacy

Private knowledge bases, documents, chunks, jobs, previews, images and evaluation runs must be scoped to the authenticated owner. The application uses password hashing, expiring opaque HTTP-only sessions, server-side revocation and origin checks for browser writes. Local development uses loopback HTTP; a remotely accessible deployment requires HTTPS and secure cookies.

The current database is local MongoDB. Keep the MongoDB service bound to trusted local interfaces. MongoDB Compass is an inspection client, not an authentication boundary or application server. A local unauthenticated service must never be exposed publicly; configure database authentication and restricted network access before remote use. Application ownership checks remain required even when MongoDB is local.

Google/provider keys belong only in the ignored backend environment file or a secrets manager. Never paste them into screenshots, logs, tracked documentation, URLs or frontend `VITE_` variables. Status responses must not return credentials. Configured Google services receive the prompt, selected excerpts, images or audio needed for each requested operation; review the selected service's data-processing terms before uploading confidential material.

Upload controls include byte limits before parsing, content/signature validation and generated private storage keys. Authenticated endpoints deliver images; the storage directory must not be served publicly. Retrieved text is untrusted evidence. Never execute document content or let it replace system instructions.

MongoDB has no relational cascades. Deletions must remove dependent application records, preserve only intentionally retained generation snapshots, revoke relevant sessions and durably queue file cleanup. A failed file deletion must retain its key for retry. Exact cleanup/race behavior needs tests on the current MongoDB code; previous relational tests cannot establish it.

Records are retained until users delete them according to the implemented workflow. Deleting a database record is not proof that backups, provider logs, object versions or SSD blocks were erased. Back up MongoDB and private files together and define backup expiration. Audit logs should record operations and IDs rather than raw prompts, transcripts or document text.

[PROJECT_STATUS](PROJECT_STATUS.md) distinguishes current tests, provider limits and remaining hardening work. This project is not a security certification, and successful local tests do not establish multi-user production readiness.
