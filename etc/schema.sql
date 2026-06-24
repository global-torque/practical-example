CREATE TABLE IF NOT EXISTS funds (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    target_raise NUMERIC(18, 2) NOT NULL DEFAULT 0,
    total_shares INTEGER NOT NULL DEFAULT 0,
    current_nav NUMERIC(18, 4) NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'draft',
    data JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_funds_slug ON funds (slug);
CREATE INDEX IF NOT EXISTS idx_funds_lower_name ON funds (lower(name));
CREATE INDEX IF NOT EXISTS idx_funds_lower_slug ON funds (lower(slug));

INSERT INTO funds (
    name,
    slug,
    description,
    target_raise,
    total_shares,
    current_nav,
    status,
    data,
    created_at,
    updated_at
)
VALUES
    (
        'Torque Income Fund',
        'torque-income-fund',
        'Seeded income fund used by the practical example API.',
        1250000.00,
        125000,
        10.1250,
        'open',
        '{
            "torque": {
                "capacityLimit": 2500000,
                "showOnDashboard": true,
                "navHistory": [{"date": "2026-01-31", "nav": 10.125}]
            }
        }'::jsonb,
        '2026-01-15T12:00:00Z',
        '2026-01-31T12:00:00Z'
    ),
    (
        'Torque Growth Fund',
        'torque-growth-fund',
        'Seeded growth fund used by the practical example API.',
        3000000.00,
        300000,
        12.8750,
        'open',
        '{
            "torque": {
                "capacityLimit": 6000000,
                "showOnDashboard": true,
                "navHistory": [{"date": "2026-02-28", "nav": 12.875}]
            }
        }'::jsonb,
        '2026-02-15T12:00:00Z',
        '2026-02-28T12:00:00Z'
    )
ON CONFLICT (slug) DO UPDATE
SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    target_raise = EXCLUDED.target_raise,
    total_shares = EXCLUDED.total_shares,
    current_nav = EXCLUDED.current_nav,
    status = EXCLUDED.status,
    data = EXCLUDED.data,
    updated_at = EXCLUDED.updated_at;
