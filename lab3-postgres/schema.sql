CREATE TABLE users (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(100) NOT NULL,
    email VARCHAR(200) NOT NULL UNIQUE
);
CREATE TABLE notes (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    body TEXT,
    tags TEXT[],
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_notes_created ON notes (created_at DESC);
INSERT INTO users (name, email) VALUES ('Айдар', 'aidar@example.com');
INSERT INTO notes (user_id, title, body, tags) VALUES (1, 'Первая заметка', 'Привет, облако', ARRAY['тест']);
INSERT INTO notes (user_id, title) VALUES (1, 'Вторая заметка'), (1, 'Третья заметка');
