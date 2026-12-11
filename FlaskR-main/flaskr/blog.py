from flask import (
    Blueprint, flash, g, redirect, render_template, request, url_for
)
from werkzeug.exceptions import abort

from flaskr.auth import login_required
from flaskr.db import get_db

bp = Blueprint('blog', __name__)


def get_available_tags():
    return get_db().execute(
        'SELECT id, name FROM tags ORDER BY name'
    ).fetchall()


def save_post_tags(db, post_id, tag_ids):
    db.execute('DELETE FROM post_tags WHERE post_id = ?', (post_id,))
    valid_tags = db.execute(
        'SELECT id FROM tags WHERE id IN ({})'.format(
            ','.join('?' for _ in tag_ids) or 'NULL'
        ),
        tag_ids
    ).fetchall()
    db.executemany(
        'INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)',
        [(post_id, tag['id']) for tag in valid_tags]
    )


def get_post_tag_ids(post_id):
    return [
        row['id'] for row in get_db().execute(
            'SELECT tag_id AS id FROM post_tags WHERE post_id = ?',
            (post_id,)
        ).fetchall()
    ]


@bp.route('/')
def index():
    db = get_db()
    search = request.args.get('q', '').strip()
    sort = request.args.get('sort', 'new')
    order = 'ASC' if sort == 'old' else 'DESC'

    query = (
        'SELECT p.id, p.title, p.body, p.tags, p.created, p.author_id, '
        'u.username, COUNT(l.id) AS like_count, '
        'MAX(CASE WHEN l.user_id = ? THEN 1 ELSE 0 END) AS liked, '
        "(SELECT GROUP_CONCAT(t.name, ', ') FROM tags t "
        'JOIN post_tags pt ON pt.tag_id = t.id '
        'WHERE pt.post_id = p.id) AS tag_names '
        'FROM post p JOIN user u ON p.author_id = u.id '
        'LEFT JOIN likes l ON l.post_id = p.id '
    )
    params = [g.user['id'] if g.user else -1]
    if search:
        query += 'WHERE p.title LIKE ? '
        params.append(f'%{search}%')
    query += (
        'GROUP BY p.id ORDER BY p.created ' + order + ', p.id ' + order
    )
    posts = db.execute(query, params).fetchall()
    return render_template(
        'blog/index.html', posts=posts, search=search, sort=sort
    )


@bp.route('/create', methods=('GET', 'POST'))
@login_required
def create():
    available_tags = get_available_tags()
    selected_tags = []

    if request.method == 'POST':
        title = request.form['title']
        body = request.form['body']
        selected_tags = request.form.getlist('tags', type=int)
        error = None

        if not title:
            error = 'Title is required.'

        if error is not None:
            flash(error)
        else:
            db = get_db()
            cursor = db.execute(
                'INSERT INTO post (title, body, author_id) VALUES (?, ?, ?)',
                (title, body, g.user['id'])
            )
            save_post_tags(db, cursor.lastrowid, selected_tags)
            db.commit()
            return redirect(url_for('blog.index'))

    return render_template(
        'blog/create.html',
        available_tags=available_tags,
        selected_tags=selected_tags
    )


def get_post(id, check_author=True):
    post = get_db().execute(
        'SELECT p.id, title, body, tags, created, author_id, username '
        'FROM post p JOIN user u ON p.author_id = u.id WHERE p.id = ?',
        (id,)
    ).fetchone()

    if post is None:
        abort(404, f"Post id {id} doesn't exist.")

    if check_author and post['author_id'] != g.user['id']:
        abort(403)

    return post


@bp.route('/<int:id>/like', methods=('POST',))
@login_required
def like(id):
    get_post(id, check_author=False)
    db = get_db()
    # A user can like a post only once; the UNIQUE constraint enforces this too.
    db.execute(
        'INSERT OR IGNORE INTO likes (post_id, user_id) VALUES (?, ?)',
        (id, g.user['id'])
    )
    db.commit()
    return redirect(request.referrer or url_for('blog.index'))


@bp.route('/<int:id>/update', methods=('GET', 'POST'))
@login_required
def update(id):
    post = get_post(id)
    available_tags = get_available_tags()
    selected_tags = get_post_tag_ids(id)

    if request.method == 'POST':
        title = request.form['title']
        body = request.form['body']
        selected_tags = request.form.getlist('tags', type=int)
        error = None

        if not title:
            error = 'Title is required.'

        if error is not None:
            flash(error)
        else:
            db = get_db()
            db.execute(
                'UPDATE post SET title = ?, body = ? WHERE id = ?',
                (title, body, id)
            )
            save_post_tags(db, id, selected_tags)
            db.commit()
            return redirect(url_for('blog.index'))

    return render_template(
        'blog/update.html',
        post=post,
        available_tags=available_tags,
        selected_tags=selected_tags
    )


@bp.route('/<int:id>/delete', methods=('POST',))
@login_required
def delete(id):
    get_post(id)
    db = get_db()
    db.execute('DELETE FROM likes WHERE post_id = ?', (id,))
    db.execute('DELETE FROM post_tags WHERE post_id = ?', (id,))
    db.execute('DELETE FROM post WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('blog.index'))


@bp.route('/user/<username>')
def user_posts(username):
    db = get_db()
    author = db.execute(
        'SELECT id, username FROM user WHERE username = ?', (username,)
    ).fetchone()
    if author is None:
        abort(404)

    posts = db.execute(
        'SELECT p.id, p.title, p.body, p.tags, p.created, p.author_id, '
        'u.username, COUNT(l.id) AS like_count, '
        'MAX(CASE WHEN l.user_id = ? THEN 1 ELSE 0 END) AS liked, '
        "(SELECT GROUP_CONCAT(t.name, ', ') FROM tags t "
        'JOIN post_tags pt ON pt.tag_id = t.id '
        'WHERE pt.post_id = p.id) AS tag_names '
        'FROM post p JOIN user u ON p.author_id = u.id '
        'LEFT JOIN likes l ON l.post_id = p.id '
        'WHERE p.author_id = ? GROUP BY p.id ORDER BY p.created DESC',
        (g.user['id'] if g.user else -1, author['id'])
    ).fetchall()
    return render_template('blog/profile.html', author=author, posts=posts)
