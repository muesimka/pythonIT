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
    """Add the features required by the practical work to an existing database."""
    db = get_db()
    tables = {
        row["name"] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    # On a fresh installation the standard `flask init-db` command creates
    # the tables after the application has been loaded.
    if "post" not in tables or "user" not in tables:
        return

    columns = {
        row["name"] for row in db.execute("PRAGMA table_info(post)").fetchall()
    }
    if "tags" not in columns:
        db.execute("ALTER TABLE post ADD COLUMN tags TEXT NOT NULL DEFAULT ''")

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
    db.commit()


    db.execute("""
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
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

    default_tags = (
        "Python", "Flask", "SQLite", "HTML", "CSS",
        "JavaScript", "Веб-разработка"
    )
    db.executemany(
        "INSERT OR IGNORE INTO tags (name) VALUES (?)",
        [(name,) for name in default_tags]
    )

    # Переносим ранее сохранённые теги из текстового поля в новую связь.
    if "tags" in columns:
        legacy_posts = db.execute(
            "SELECT id, tags FROM post WHERE tags IS NOT NULL AND tags != ''"
        ).fetchall()
        for post in legacy_posts:
            for name in (item.strip() for item in post["tags"].split(",")):
                if not name:
                    continue
                db.execute(
                    "INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,)
                )
                tag = db.execute(
                    "SELECT id FROM tags WHERE name = ?", (name,)
                ).fetchone()
                db.execute(
                    "INSERT OR IGNORE INTO post_tags (post_id, tag_id) "
                    "VALUES (?, ?)",
                    (post["id"], tag["id"])
                )
    db.commit()
