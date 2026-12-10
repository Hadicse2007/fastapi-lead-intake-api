
CREATE TABLE IF NOT EXISTS leads (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    event_id TEXT NOT NULL UNIQUE,

    request_id UUID NOT NULL UNIQUE,

    name TEXT NOT NULL,

    email VARCHAR(254) NOT NULL,

    phone TEXT,

    message TEXT NOT NULL,

    processing_status VARCHAR(20)
        NOT NULL DEFAULT 'pending',

    external_crm_id TEXT,

    created_at TIMESTAMPTZ
        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_leads_processing_status
        CHECK (
            processing_status IN (
                'pending',
                'processing',
                'completed',
                'failed',
                'needs_review'
            )
        )
);


-- Events table
CREATE TABLE IF NOT EXISTS events (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    lead_id BIGINT NOT NULL,

    event_type VARCHAR(50) NOT NULL,

    event_data JSONB,

    created_at TIMESTAMPTZ
        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_events_lead
        FOREIGN KEY (lead_id)
        REFERENCES leads (id)
        ON DELETE CASCADE
);

-- Index for faster event lookup by lead
CREATE INDEX IF NOT EXISTS idx_events_lead_id
    ON events (lead_id);