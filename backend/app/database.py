import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "app.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        bio TEXT,
        avatar TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS user_preferences (
        user_id TEXT PRIMARY KEY,
        favorite_genres TEXT, -- JSON array
        favorite_authors TEXT, -- JSON array
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS user_ratings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id INTEGER NOT NULL,
        rating REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, book_id),
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS user_library (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id INTEGER NOT NULL,
        status TEXT NOT NULL, -- 'saved', 'reading', 'read'
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, book_id),
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS user_interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id INTEGER NOT NULL,
        action TEXT NOT NULL, -- 'like', 'dislike', 'view', 'purchase'
        weight REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS reading_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id INTEGER NOT NULL,
        finished_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        notes TEXT,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS viewing_durations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id INTEGER NOT NULL,
        duration_seconds REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS disliked_recommendations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        book_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, book_id),
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS book_descriptions_cache (
        book_id INTEGER PRIMARY KEY,
        isbn TEXT,
        description TEXT,
        source TEXT,
        cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_ratings_user ON user_ratings(user_id);
    CREATE INDEX IF NOT EXISTS idx_library_user ON user_library(user_id);
    CREATE INDEX IF NOT EXISTS idx_interactions_user ON user_interactions(user_id);
    CREATE INDEX IF NOT EXISTS idx_viewing_user ON viewing_durations(user_id);
    CREATE INDEX IF NOT EXISTS idx_disliked_user ON disliked_recommendations(user_id);
    """)

    conn.commit()
    conn.close()
    seed_demo_users()

def seed_demo_users():
    conn = get_db()
    cursor = conn.cursor()

    # Check if demo users exist
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        return

    print("Seeding initial demo user profiles...")

    # Avinash - Primary Profile
    cursor.execute("""
    INSERT INTO users (user_id, name, bio, avatar)
    VALUES (?, ?, ?, ?)
    """, ("avinash", "Avinash", "AI & Machine Learning engineer exploring personalized book recommendations.", "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150"))

    cursor.execute("""
    INSERT INTO user_preferences (user_id, favorite_genres, favorite_authors)
    VALUES (?, ?, ?)
    """, ("avinash", json.dumps(["Science Fiction", "Mystery & Thriller", "Classics"]), json.dumps(["George Orwell", "Frank Herbert", "Arthur Conan Doyle"])))

    for bid, r in [(124, 5.0), (13, 5.0), (48, 4.5), (107, 4.0)]:
        cursor.execute("INSERT OR REPLACE INTO user_ratings (user_id, book_id, rating) VALUES (?, ?, ?)", ("avinash", bid, r))

    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("avinash", 124, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("avinash", 13, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("avinash", 188, "saved"))

    # Aarav Sharma - Sci-Fi / Tech enthusiast
    cursor.execute("""
    INSERT INTO users (user_id, name, bio, avatar)
    VALUES (?, ?, ?, ?)
    """, ("aarav", "Aarav Sharma", "AI & Robotics Researcher. Avid reader of science fiction, cyberpunk, and dystopian futures.", "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150"))

    cursor.execute("""
    INSERT INTO user_preferences (user_id, favorite_genres, favorite_authors)
    VALUES (?, ?, ?)
    """, ("aarav", json.dumps(["Science Fiction", "Science & Technology", "Classics"]), json.dumps(["George Orwell", "Frank Herbert", "Isaac Asimov", "William Gibson"])))

    # Aarav's ratings
    # 13: 1984 (5.0), 124: Dune (5.0), 48: Brave New World (5.0), 503: Neuromancer (4.5), 580: Foundation (5.0), 52: Twilight - New Moon (1.0)
    aarav_ratings = [
        (13, 5.0),
        (124, 5.0),
        (48, 5.0),
        (503, 4.5),
        (580, 5.0),
        (52, 1.0)
    ]
    for bid, r in aarav_ratings:
        cursor.execute("INSERT OR REPLACE INTO user_ratings (user_id, book_id, rating) VALUES (?, ?, ?)", ("aarav", bid, r))

    # Aarav's library & interactions
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("aarav", 13, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("aarav", 124, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("aarav", 48, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("aarav", 188, "saved")) # The Lord of the Rings
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("aarav", 169, "reading")) # Snow Crash

    cursor.execute("INSERT INTO reading_history (user_id, book_id, notes) VALUES (?, ?, ?)", ("aarav", 13, "Masterpiece on surveillance and totalitarian regimes."))
    cursor.execute("INSERT INTO reading_history (user_id, book_id, notes) VALUES (?, ?, ?)", ("aarav", 124, "Incredible worldbuilding and ecology."))

    cursor.execute("INSERT INTO user_interactions (user_id, book_id, action, weight) VALUES (?, ?, ?, ?)", ("aarav", 124, "like", 1.0))
    cursor.execute("INSERT INTO user_interactions (user_id, book_id, action, weight) VALUES (?, ?, ?, ?)", ("aarav", 13, "purchase", 2.0))

    # Priya Patel - Romance, Mystery & Contemporary
    cursor.execute("""
    INSERT INTO users (user_id, name, bio, avatar)
    VALUES (?, ?, ?, ?)
    """, ("priya", "Priya Patel", "Literature major exploring psychological thrillers, period romances, and poignant contemporary novels.", "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=150"))

    cursor.execute("""
    INSERT INTO user_preferences (user_id, favorite_genres, favorite_authors)
    VALUES (?, ?, ?)
    """, ("priya", json.dumps(["Romance", "Mystery & Thriller", "Young Adult"]), json.dumps(["Jane Austen", "Gillian Flynn", "John Green", "Agatha Christie"])))

    # Priya's ratings
    # 10: Pride and Prejudice (5.0), 32: Gone Girl (5.0), 6: The Fault in Our Stars (5.0), 64: The Girl on the Train (4.5), 118: Me Before You (5.0), 138: The Martian (2.0)
    priya_ratings = [
        (10, 5.0),
        (32, 5.0),
        (6, 5.0),
        (64, 4.5),
        (118, 5.0),
        (138, 2.0)
    ]
    for bid, r in priya_ratings:
        cursor.execute("INSERT OR REPLACE INTO user_ratings (user_id, book_id, rating) VALUES (?, ?, ?)", ("priya", bid, r))

    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("priya", 10, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("priya", 32, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("priya", 6, "read"))
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("priya", 23, "saved")) # To Kill a Mockingbird
    cursor.execute("INSERT OR REPLACE INTO user_library (user_id, book_id, status) VALUES (?, ?, ?)", ("priya", 307, "reading")) # Sharp Objects

    cursor.execute("INSERT INTO reading_history (user_id, book_id, notes) VALUES (?, ?, ?)", ("priya", 10, "Elizabeth Bennet and Mr. Darcy - timeless romance."))
    cursor.execute("INSERT INTO reading_history (user_id, book_id, notes) VALUES (?, ?, ?)", ("priya", 32, "Unpredictable plot twist in modern psychological thriller."))

    cursor.execute("INSERT INTO user_interactions (user_id, book_id, action, weight) VALUES (?, ?, ?, ?)", ("priya", 10, "like", 1.0))
    cursor.execute("INSERT INTO user_interactions (user_id, book_id, action, weight) VALUES (?, ?, ?, ?)", ("priya", 32, "purchase", 2.0))

    # Reviewer / Cold Start User
    cursor.execute("""
    INSERT INTO users (user_id, name, bio, avatar)
    VALUES (?, ?, ?, ?)
    """, ("reviewer", "Prof. Reviewer", "New user account to test cold-start onboarding, algorithm switching, and live real-time preference learning.", "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150"))

    cursor.execute("""
    INSERT INTO user_preferences (user_id, favorite_genres, favorite_authors)
    VALUES (?, ?, ?)
    """, ("reviewer", json.dumps([]), json.dumps([])))

    conn.commit()
    conn.close()
    print("Demo users seeded successfully.")

def reset_demo_data():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()

if __name__ == "__main__":
    init_db()

