ALTER TABLE user_settings ADD COLUMN IF NOT EXISTS google_client_id TEXT;
ALTER TABLE user_settings ADD COLUMN IF NOT EXISTS google_client_secret TEXT;
