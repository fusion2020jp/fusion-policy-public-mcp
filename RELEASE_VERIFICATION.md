# Release verification — 2026-12-30

Version: MCP server 2.1.3 / database schema 2.1.1.

- Database SHA-256: `08a1cb28e3b0bfff6db90516588eda194a770979bbc04a836ceec7bb759be61c`
- Size: 76,361,728 bytes.
- 752 documents (578 full_text / 174 metadata_only), 7,144 indexed pages, 2,729 utterances.
- Strict schema, referential integrity, rights-manifest parity, FTS parity, and freelist checks: PASS.
- 12 unit/integration tests, including all 10 tools with the real database and 20 concurrent requests: PASS.
- stdio initialize, tool list (10), list_categories: PASS.
- Keyword scan for local paths and known private directory/DB markers: no matches in page text, utterance text, and titles. Two email-like strings in source pages were published government contact information.
- Not verified: Docker runtime, independent rights review of every source page and live source reachability, external identity/linkage or hosted app review.
- No public endpoint, cloud deployment, or billable usage is part of this release. Loopback is the HTTP default; hosted operation is not supported.

Rights classifications represent the existing catalog review, not a guarantee of permission for additional third-party materials. Report corrections privately to the project maintainer.
