-- Public SQLite schema for fusion-policy-public-mcp v2.1.1
-- Strictly contains ONLY allowlisted public columns and tables (no rel_path, no stance).

CREATE TABLE metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    public_id TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    is_minutes INTEGER NOT NULL DEFAULT 0 CHECK (is_minutes IN (0, 1)),
    title TEXT NOT NULL,
    site_host_publisher TEXT NOT NULL,
    document_author TEXT NOT NULL,
    date_iso TEXT,
    date_type TEXT NOT NULL DEFAULT 'unknown',
    meeting_date TEXT,
    decision_date TEXT,
    publication_date TEXT,
    scheduled_date TEXT,
    source_page_count INTEGER NOT NULL DEFAULT 0 CHECK (source_page_count >= 0),
    indexed_page_count INTEGER NOT NULL DEFAULT 0 CHECK (indexed_page_count >= 0),
    source_url TEXT NOT NULL,
    portal_url TEXT,
    fetched_at TEXT,
    sha256 TEXT UNIQUE NOT NULL,
    byte_size INTEGER NOT NULL CHECK (byte_size >= 0),
    publication_level TEXT NOT NULL CHECK (publication_level IN ('full_text', 'metadata_only')),
    terms_url TEXT NOT NULL,
    license_type TEXT NOT NULL,
    rights_reviewed_at TEXT NOT NULL,
    permitted_scope TEXT NOT NULL
);

CREATE TABLE pages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL REFERENCES documents(id),
    public_id TEXT NOT NULL,
    page_num INTEGER NOT NULL CHECK (page_num >= 1),
    text TEXT NOT NULL,
    UNIQUE(doc_id, page_num)
);

CREATE TABLE utterances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    public_utt_id TEXT UNIQUE NOT NULL,
    doc_id INTEGER NOT NULL REFERENCES documents(id),
    doc_public_id TEXT NOT NULL,
    category TEXT NOT NULL,
    date_iso TEXT,
    meeting_date TEXT,
    page_start INTEGER NOT NULL CHECK (page_start >= 1),
    page_end INTEGER NOT NULL CHECK (page_end >= page_start),
    canonical_name TEXT NOT NULL,
    affiliation TEXT NOT NULL,
    text TEXT NOT NULL
);

CREATE INDEX idx_documents_public_id ON documents(public_id);
CREATE INDEX idx_documents_cat_date ON documents(category, date_iso);
CREATE INDEX idx_documents_pub_level ON documents(publication_level);
CREATE INDEX idx_pages_doc_page ON pages(doc_id, page_num);
CREATE INDEX idx_utterances_doc ON utterances(doc_id);
CREATE INDEX idx_utterances_cat_date ON utterances(category, date_iso);

CREATE VIRTUAL TABLE pages_fts USING fts5(
    public_id UNINDEXED,
    category UNINDEXED,
    date_iso UNINDEXED,
    page_num UNINDEXED,
    text,
    tokenize='unicode61'
);

CREATE VIRTUAL TABLE utterances_fts USING fts5(
    public_utt_id UNINDEXED,
    doc_public_id UNINDEXED,
    date_iso UNINDEXED,
    canonical_name,
    text,
    tokenize='unicode61'
);
