-- URN:NBN:ID Registry Schema
-- Dijalankan saat container PostgreSQL pertama kali start

CREATE TABLE IF NOT EXISTS urn_registry (
    id SERIAL PRIMARY KEY,
    urn TEXT UNIQUE NOT NULL,
    document_pid TEXT UNIQUE NOT NULL,
    target_url TEXT NOT NULL,
    title TEXT,
    creator TEXT,
    publisher TEXT,
    publication_date TEXT,
    resource_type TEXT DEFAULT 'text',
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'deleted')),
    minted_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS urn_resolution_log (
    id SERIAL PRIMARY KEY,
    urn TEXT NOT NULL,
    resolved_to TEXT NOT NULL,
    resolver_ip TEXT,
    user_agent TEXT,
    resolved_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_urn_registry_urn ON urn_registry(urn);
CREATE INDEX IF NOT EXISTS idx_urn_registry_pid ON urn_registry(document_pid);
CREATE INDEX IF NOT EXISTS idx_urn_registry_status ON urn_registry(status);
CREATE INDEX IF NOT EXISTS idx_urn_log_urn ON urn_resolution_log(urn);
CREATE INDEX IF NOT EXISTS idx_urn_log_date ON urn_resolution_log(resolved_at);
