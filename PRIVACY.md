# Privacy Policy

Last updated: 2026-12-29

This document matches the `/privacy` endpoint served by `http_server.py`.

## 1. Operator & Contact / Correction-Deletion Procedure
- **Operator**: To be finalized upon formal publication approval (before public launch and directory submission).
- **Contact / Correction & Deletion Requests**: A live support endpoint (`/support`) and public repository contact channel will be established and published prior to external launch. Requests regarding personal data or source corrections will be reviewed and addressed promptly.

## 2. Application Logs vs. Hosting Platform Logs
- This MCP server is read-only and requires no user registration, authentication, cookies, or client-side tracking.
- **Application layer**: Does **not** log or persist search query text, prompt contents, or raw client IP addresses.
- **Hosting platform layer (Google Cloud Run, etc.)**: Standard infrastructure HTTP request logs generated automatically by the cloud provider may include timestamps, HTTP methods, request paths, status codes, latencies, and source IP addresses. Retention periods (e.g., Cloud Logging default 30 days) and processors (Google Cloud) follow the actual cloud project configuration and are used strictly for operational reliability and abuse prevention.

## 3. Third-Party Sharing
No logs or usage data are sold or shared with third parties except as required by law or standard cloud hosting operations.

## 4. Personal Data in Indexed Primary Sources
Indexed records are strictly limited to publicly released government policy documents and official meeting minutes. Unpublished personal data and non-official personal contact details are excluded.
