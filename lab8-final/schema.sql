CREATE TABLE IF NOT EXISTS notes (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    body TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS attachments (
    id SERIAL PRIMARY KEY,
    note_id INT NOT NULL REFERENCES notes(id),
    s3_key TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_attachments_note ON attachments (note_id);
