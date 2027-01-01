-- Public SQLite / Cloudflare D1 schema for fusion-policy-public-mcp v2.7.0-r3
-- Primary public candidate: investment-holdback edition (public_investment physically excluded)
-- Preserves v2.6.1 base data: 756 docs, 7,181 pages, 2,957 utterances, 500 glossary entries.

CREATE TABLE metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    public_id TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL CHECK (category != 'market_announcements'),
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

-- ---------------------------------------------------------------------------
-- v2.7.0-r3 Normalized Public Funding Tables
-- ---------------------------------------------------------------------------

CREATE TABLE organizations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    organization_id TEXT UNIQUE NOT NULL,
    organization_name TEXT NOT NULL,
    corporate_number TEXT,
    organization_type TEXT NOT NULL CHECK (
        organization_type IN (
            'startup', 'large_or_sme_company', 'university', 'national_research_institute',
            'executive_agency', 'government_financial_institution', 'university_public_fund',
            'foreign_company', 'other'
        )
    ),
    gbiz_verification_status TEXT NOT NULL CHECK (
        gbiz_verification_status IN ('verified_corporate_number', 'foreign_entity_no_jp_number', 'unconfirmed')
    ),
    notes TEXT NOT NULL DEFAULT ''
);

CREATE TABLE funding_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id TEXT UNIQUE NOT NULL,
    doc_public_id TEXT NOT NULL DEFAULT '',
    source_title TEXT NOT NULL,
    issuer TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (
        source_type IN (
            'government_or_agency_official',
            'public_financial_institution_official',
            'university_public_fund_official',
            'company_official_release'
        )
    ),
    official_url TEXT NOT NULL,
    source_page TEXT NOT NULL DEFAULT '',
    publication_date TEXT,
    last_updated_date TEXT,
    fetched_at TEXT NOT NULL DEFAULT '',
    byte_size INTEGER NOT NULL DEFAULT 0 CHECK (byte_size >= 0),
    sha256 TEXT NOT NULL,
    terms_url TEXT NOT NULL,
    license_type TEXT NOT NULL,
    rights_reviewed_at TEXT NOT NULL,
    publication_level TEXT NOT NULL CHECK (publication_level IN ('full_text', 'metadata_only'))
);

CREATE TABLE funding_programs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id TEXT UNIQUE NOT NULL,
    funding_agency TEXT NOT NULL,
    funding_program TEXT NOT NULL,
    fiscal_year TEXT NOT NULL,
    call_round TEXT NOT NULL DEFAULT '',
    funding_type TEXT NOT NULL CHECK (
        funding_type IN ('subsidy', 'grant_research', 'contract_commission', 'fund_endowment', 'procurement')
    ),
    program_url TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES funding_sources(source_id)
);

CREATE TABLE funding_awards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    award_id TEXT UNIQUE NOT NULL,
    program_id TEXT NOT NULL REFERENCES funding_programs(program_id),
    project_name TEXT NOT NULL,
    funding_type TEXT NOT NULL CHECK (
        funding_type IN ('subsidy', 'grant_research', 'contract_commission', 'fund_endowment', 'procurement')
    ),
    funding_status TEXT NOT NULL CHECK (
        funding_status IN ('conditional_selection', 'formal_selection', 'grant_decision', 'stage_gate_approved', 'ongoing', 'completed', 'cancelled', 'unconfirmed')
    ),
    amount_type TEXT NOT NULL CHECK (
        amount_type IN (
            'national_budget', 'program_budget', 'fund_endowment', 'call_total',
            'applied_total', 'proposal_amount', 'selected_project_total', 'eligible_expense',
            'grant_cap', 'grant_decision_amount', 'actual_disbursement',
            'contract_amount', 'undisclosed'
        )
    ),
    amount_precision TEXT NOT NULL DEFAULT 'undisclosed' CHECK (
        amount_precision IN ('exact', 'approximate', 'undisclosed')
    ),
    amount_jpy INTEGER,
    original_amount TEXT NOT NULL DEFAULT '',
    payer TEXT NOT NULL,
    recipient TEXT NOT NULL,
    selection_decision_date TEXT,
    grant_decision_date TEXT,
    official_publication_date TEXT,
    company_announcement_date TEXT,
    source_last_updated_date TEXT,
    grant_fiscal_years TEXT NOT NULL DEFAULT '',
    decision_date TEXT,
    publication_date TEXT,
    project_period TEXT NOT NULL DEFAULT '',
    fusion_use_scope TEXT NOT NULL DEFAULT 'fusion_direct',
    source_id TEXT NOT NULL REFERENCES funding_sources(source_id),
    source_type TEXT NOT NULL DEFAULT 'government_or_agency_official',
    agency_confirmation_status TEXT NOT NULL DEFAULT 'confirmed_by_agency' CHECK (
        agency_confirmation_status IN ('confirmed_by_agency', 'pending_agency_confirmation', 'unconfirmed')
    ),
    source_page TEXT NOT NULL DEFAULT '',
    verification_status TEXT NOT NULL CHECK (
        verification_status IN (
            'verified_primary_source',
            'company_release_pending_agency_confirmation',
            'partial_amount_undisclosed',
            'unconfirmed'
        )
    ),
    publication_level TEXT NOT NULL CHECK (publication_level IN ('full_text', 'metadata_only'))
);

CREATE TABLE funding_participants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    award_id TEXT NOT NULL REFERENCES funding_awards(award_id),
    organization_id TEXT NOT NULL REFERENCES organizations(organization_id),
    participant_role TEXT NOT NULL CHECK (
        participant_role IN ('representative', 'co_implementer', 'subcontractor', 'fund_holder', 'operational_support', 'pm_host_institution')
    ),
    is_direct_recipient INTEGER NOT NULL DEFAULT 0 CHECK (is_direct_recipient IN (0, 1)),
    notes TEXT NOT NULL DEFAULT '',
    UNIQUE(award_id, organization_id, participant_role)
);

CREATE TABLE funding_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT UNIQUE NOT NULL,
    award_id TEXT NOT NULL REFERENCES funding_awards(award_id),
    event_type TEXT NOT NULL CHECK (
        event_type IN ('initial_selection', 'conditional_selection', 'formal_selection', 'stage_gate_approval', 'grant_decision', 'plan_change', 'termination')
    ),
    event_date TEXT,
    publication_date TEXT,
    amount_type TEXT NOT NULL,
    amount_precision TEXT NOT NULL DEFAULT 'undisclosed',
    amount_jpy INTEGER,
    original_amount TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES funding_sources(source_id),
    source_type TEXT NOT NULL DEFAULT 'government_or_agency_official',
    source_page TEXT NOT NULL DEFAULT ''
);

CREATE TABLE investment_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    investment_id TEXT UNIQUE NOT NULL,
    investor_org_id TEXT NOT NULL REFERENCES organizations(organization_id),
    target_org_id TEXT NOT NULL REFERENCES organizations(organization_id),
    investment_type TEXT NOT NULL CHECK (investment_type IN ('equity', 'loan', 'convertible', 'fund_lp', 'other')),
    investment_channel TEXT NOT NULL DEFAULT 'fund_indirect' CHECK (
        investment_channel IN ('direct_equity', 'fund_indirect', 'lp_commitment', 'loan', 'guarantee', 'other')
    ),
    investment_scheme TEXT NOT NULL DEFAULT '',
    round_name TEXT NOT NULL DEFAULT '',
    round_total_jpy INTEGER,
    round_total_original TEXT NOT NULL DEFAULT '',
    investor_amount_jpy INTEGER,
    investor_amount_original TEXT NOT NULL DEFAULT '非公表',
    announcement_date TEXT,
    source_id TEXT NOT NULL REFERENCES funding_sources(source_id),
    source_page TEXT NOT NULL DEFAULT '',
    verification_status TEXT NOT NULL CHECK (verification_status IN ('verified_official_release', 'partial_amount_undisclosed', 'unconfirmed')),
    publication_level TEXT NOT NULL CHECK (publication_level IN ('full_text', 'metadata_only'))
);

CREATE TABLE funding_coverage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    coverage_id TEXT UNIQUE NOT NULL,
    funding_agency TEXT NOT NULL,
    funding_program TEXT NOT NULL,
    fiscal_year TEXT NOT NULL,
    call_round TEXT NOT NULL DEFAULT '',
    official_award_count INTEGER,
    recorded_award_count INTEGER NOT NULL DEFAULT 0,
    corporate_number_verified_count INTEGER NOT NULL DEFAULT 0,
    amount_verified_count INTEGER NOT NULL DEFAULT 0,
    undisclosed_amount_count INTEGER NOT NULL DEFAULT 0,
    unretrievable_docs_count INTEGER NOT NULL DEFAULT 0,
    coverage_status TEXT NOT NULL CHECK (coverage_status IN ('complete_for_call', 'partial_verified', 'not_yet_surveyed', 'held_back_pending_audit')),
    notes TEXT NOT NULL DEFAULT ''
);

-- Indexes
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
CREATE INDEX idx_orgs_corp_num ON organizations(corporate_number);
CREATE INDEX idx_orgs_type ON organizations(organization_type);
CREATE INDEX idx_programs_agency_fy ON funding_programs(funding_agency, fiscal_year);
CREATE INDEX idx_awards_program ON funding_awards(program_id);
CREATE INDEX idx_awards_type_status ON funding_awards(funding_type, funding_status);
CREATE INDEX idx_awards_dates ON funding_awards(decision_date, publication_date);
CREATE INDEX idx_participants_org ON funding_participants(organization_id);
CREATE INDEX idx_participants_award ON funding_participants(award_id);
CREATE INDEX idx_events_award ON funding_events(award_id);
CREATE INDEX idx_invest_target ON investment_events(target_org_id);
CREATE INDEX idx_invest_investor ON investment_events(investor_org_id);
CREATE INDEX idx_invest_date ON investment_events(announcement_date);

-- FTS5 Virtual Tables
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
