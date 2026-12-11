import sqlite3

import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf8"))


@click.command("init-db")
def init_db_command():
    """Clear the existing data and create new tables."""
    init_db()
    click.echo("Initialized the database.")


def init_app(app):
    """Register database functions with the Flask app."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)



def ensure_schema():
    """Create the tag directory and migrate legacy comma-separated tags."""
    db = get_db()
    tables = {
        row["name"] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "post" not in tables or "user" not in tables:
        return

    db.execute("""
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS post_tags (
            post_id INTEGER NOT NULL,
            tag_id INTEGER NOT NULL,
            PRIMARY KEY (post_id, tag_id),
            FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE CASCADE
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            UNIQUE (post_id, user_id),
            FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE
        )
    """)

    default_tags = ('Python', 'Flask', 'SQLite', 'HTML', 'CSS', 'JavaScript', 'Учёба')
    db.executemany('INSERT OR IGNORE INTO tags (name) VALUES (?)',
                   [(name,) for name in default_tags])

    post_columns = {
        row['name'] for row in db.execute('PRAGMA table_info(post)').fetchall()
    }
    # Migrate old projects where tags were stored in post.tags as comma-separated text.
    if 'tags' in post_columns:
        legacy_posts = db.execute(
            'SELECT id, tags FROM post WHERE tags IS NOT NULL AND TRIM(tags) != ? AND id NOT IN (SELECT post_id FROM post_tags)',
            ('',)
        ).fetchall()
        for post in legacy_posts:
            for raw_name in post['tags'].split(','):
                name = raw_name.strip()
                if not name:
                    continue
                db.execute('INSERT OR IGNORE INTO tags (name) VALUES (?)', (name,))
                tag = db.execute('SELECT id FROM tags WHERE name = ?', (name,)).fetchone()
                db.execute('INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)',
                           (post['id'], tag['id']))
    db.commit()
