-- Public SQLite / Cloudflare D1 schema for fusion-policy-public-mcp v2.6.0
-- Includes:
--   1. `documents` + `pages` + `pages_fts` (rights-separated full_text vs metadata_only)
--   2. `utterances` + `utterances_fts` (v2.6.0 primary-source speaker & affiliation audit)
--   3. `glossary_entries` + `glossary_entries_fts` (official_glossary category: core & supplementary)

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
    source_url TEXT NOT NULL,
    raw_speaker_label TEXT NOT NULL,
    canonical_name TEXT NOT NULL,
    affiliation_at_meeting TEXT NOT NULL,
    speaker_verification_status TEXT NOT NULL CHECK (
        speaker_verification_status IN (
            'verified_from_meeting_roster',
            'institutional_label',
            'ambiguous_on_roster',
            'unconfirmed_not_on_roster'
        )
    ),
    affiliation_verification_status TEXT NOT NULL CHECK (
        affiliation_verification_status IN (
            'verified_from_meeting_roster',
            'role_only_in_minutes',
            'institutional_label',
            'unconfirmed'
        )
    ),
    affiliation_source_url TEXT NOT NULL DEFAULT '',
    affiliation_source_page INTEGER,
    text TEXT NOT NULL
);

CREATE TABLE glossary_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    public_entry_id TEXT UNIQUE NOT NULL,
    doc_id INTEGER NOT NULL REFERENCES documents(id),
    doc_public_id TEXT NOT NULL,
    term TEXT NOT NULL,
    term_normalized TEXT NOT NULL,
    reading_or_en TEXT NOT NULL DEFAULT '',
    definition_text TEXT NOT NULL DEFAULT '',
    issuer TEXT NOT NULL,
    source_title TEXT NOT NULL,
    published_or_updated_date TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL,
    page_start INTEGER,
    page_end INTEGER,
    html_heading TEXT NOT NULL DEFAULT '',
    html_anchor TEXT NOT NULL DEFAULT '',
    material_type TEXT NOT NULL CHECK (material_type IN ('用語集', 'FAQ', '技術解説')),
    collection_tier TEXT NOT NULL CHECK (collection_tier IN ('core', 'supplementary')),
    applicable_scope TEXT NOT NULL,
    fetched_at TEXT NOT NULL DEFAULT '',
    sha256 TEXT NOT NULL,
    publication_level TEXT NOT NULL CHECK (publication_level IN ('full_text', 'metadata_only')),
    terms_url TEXT NOT NULL
);

CREATE INDEX idx_documents_public_id ON documents(public_id);
CREATE INDEX idx_documents_cat_date ON documents(category, date_iso);
CREATE INDEX idx_documents_pub_level ON documents(publication_level);
CREATE INDEX idx_pages_doc_page ON pages(doc_id, page_num);
CREATE INDEX idx_utterances_doc ON utterances(doc_id);
CREATE INDEX idx_utterances_cat_date ON utterances(category, date_iso);
CREATE INDEX idx_utterances_speaker ON utterances(canonical_name);
CREATE INDEX idx_utterances_verif ON utterances(speaker_verification_status, affiliation_verification_status);
CREATE INDEX idx_glossary_doc ON glossary_entries(doc_id);
CREATE INDEX idx_glossary_term_norm ON glossary_entries(term_normalized);
CREATE INDEX idx_glossary_tier_pub ON glossary_entries(collection_tier, publication_level);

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
    affiliation_at_meeting,
    text,
    tokenize='unicode61'
);

CREATE VIRTUAL TABLE glossary_entries_fts USING fts5(
    public_entry_id UNINDEXED,
    doc_public_id UNINDEXED,
    collection_tier UNINDEXED,
    publication_level UNINDEXED,
    term,
    term_normalized,
    reading_or_en,
    definition_text,
    tokenize='unicode61'
);
