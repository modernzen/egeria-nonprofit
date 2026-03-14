-- Initial schema for Egeria Nonprofit

CREATE TABLE IF NOT EXISTS papers (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    authors TEXT NOT NULL DEFAULT '[]',        -- JSON array
    abstract TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL,                       -- arXiv, semantic_scholar, openalex
    external_id TEXT NOT NULL,
    published_date TEXT,
    categories TEXT NOT NULL DEFAULT '[]',      -- JSON array
    citation_count INTEGER NOT NULL DEFAULT 0,
    relevance_score REAL NOT NULL DEFAULT 0.0,
    summary TEXT NOT NULL DEFAULT '',
    discovered_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_papers_source ON papers(source);
CREATE INDEX IF NOT EXISTS idx_papers_discovered ON papers(discovered_at);

CREATE TABLE IF NOT EXISTS policy_briefs (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    source_paper_ids TEXT NOT NULL DEFAULT '[]', -- JSON array
    status TEXT NOT NULL DEFAULT 'draft',
    reviewer_notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    reviewed_at TEXT,
    published_at TEXT
);

CREATE TABLE IF NOT EXISTS donations (
    id TEXT PRIMARY KEY,
    stripe_payment_link_id TEXT NOT NULL DEFAULT '',
    stripe_session_id TEXT NOT NULL DEFAULT '',
    amount_cents INTEGER NOT NULL,
    currency TEXT NOT NULL DEFAULT 'usd',
    donor_email TEXT NOT NULL DEFAULT '',
    donor_name TEXT NOT NULL DEFAULT '',
    donation_type TEXT NOT NULL DEFAULT 'one_time',
    campaign TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_donations_campaign ON donations(campaign);

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    luma_event_id TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    start_time TEXT,
    end_time TEXT,
    location TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    cover_image_url TEXT NOT NULL DEFAULT '',
    capacity INTEGER,
    rsvp_count INTEGER NOT NULL DEFAULT 0,
    donation_link TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contacts (
    email TEXT PRIMARY KEY,
    name TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS funnels (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    trigger TEXT NOT NULL DEFAULT '',
    steps TEXT NOT NULL DEFAULT '[]',          -- JSON array of step objects
    donation_ask TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS funnel_enrollments (
    contact_email TEXT NOT NULL,
    funnel_id TEXT NOT NULL,
    current_step INTEGER NOT NULL DEFAULT 0,
    enrolled_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (contact_email, funnel_id),
    FOREIGN KEY (contact_email) REFERENCES contacts(email),
    FOREIGN KEY (funnel_id) REFERENCES funnels(id)
);

CREATE TABLE IF NOT EXISTS email_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    campaign TEXT NOT NULL DEFAULT '',
    funnel_id TEXT NOT NULL DEFAULT '',
    sent_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_email_log_recipient ON email_log(recipient);
CREATE INDEX IF NOT EXISTS idx_email_log_campaign ON email_log(campaign);
