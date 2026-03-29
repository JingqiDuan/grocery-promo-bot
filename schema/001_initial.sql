-- Initial schema for Grocery Promo Bot
-- Run this in your Supabase SQL editor to set up the database

CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    telegram_id BIGINT UNIQUE NOT NULL,
    username TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'active', 'banned')),
    language TEXT NOT NULL DEFAULT 'auto',
    daily_msg_count INT NOT NULL DEFAULT 0,
    last_msg_date DATE,
    reminder_hours INT[] NOT NULL DEFAULT '{24}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_promotions (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    store_name TEXT NOT NULL,
    item_name TEXT NOT NULL,
    description TEXT,
    discount_type TEXT CHECK (discount_type IN ('percent', 'fixed', 'special_price', 'buy_x_get_y', 'other')),
    discount_value NUMERIC(10, 2),
    original_price NUMERIC(10, 2),
    sale_price NUMERIC(10, 2),
    unit_quantity TEXT,
    member_card_req BOOLEAN NOT NULL DEFAULT FALSE,
    stock_limited BOOLEAN NOT NULL DEFAULT FALSE,
    expiry_date DATE,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'used', 'expired')),
    reminder_sent INT NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'manual' CHECK (source IN ('manual', 'photo', 'scraper')),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_promotions_user_expiry
    ON user_promotions (user_id, expiry_date);

CREATE TABLE IF NOT EXISTS community_promotions (
    id BIGSERIAL PRIMARY KEY,
    shared_by BIGINT REFERENCES users(id) ON DELETE SET NULL,
    store_name TEXT NOT NULL,
    item_name TEXT NOT NULL,
    description TEXT,
    discount_type TEXT,
    discount_value NUMERIC(10, 2),
    original_price NUMERIC(10, 2),
    sale_price NUMERIC(10, 2),
    unit_quantity TEXT,
    member_card_req BOOLEAN NOT NULL DEFAULT FALSE,
    stock_limited BOOLEAN NOT NULL DEFAULT FALSE,
    expiry_date DATE,
    source TEXT NOT NULL DEFAULT 'user' CHECK (source IN ('user', 'scraper')),
    flag_count INT NOT NULL DEFAULT 0,
    upvote_count INT NOT NULL DEFAULT 0,
    telegram_msg_id BIGINT,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_community_promotions_expiry
    ON community_promotions (expiry_date);

CREATE TABLE IF NOT EXISTS community_flags (
    id BIGSERIAL PRIMARY KEY,
    promotion_id BIGINT NOT NULL REFERENCES community_promotions(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (promotion_id, user_id)
);

CREATE TABLE IF NOT EXISTS invite_codes (
    id BIGSERIAL PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    created_by BIGINT REFERENCES users(id) ON DELETE SET NULL,
    uses_remaining INT NOT NULL DEFAULT 1,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS scraper_runs (
    id BIGSERIAL PRIMARY KEY,
    scraper_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('success', 'failed', 'running')),
    deals_found INT NOT NULL DEFAULT 0,
    error_message TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ
);
