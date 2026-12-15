"""메인 라우트: 홈(무작위 테스트), 테스트 상세/플레이, 투표, 댓글, 신고, 만들기, 검색, 카테고리, 개인정보처리방침."""
import random

from flask import Blueprint, abort, redirect, render_template, request, session, url_for

import config
from app.db import get_db
from app.filters import ANIMALS, contains_banned
from app.seed import CATEGORIES

bp = Blueprint("main", __name__)


def _popular(limit=10):
    db = get_db()
    rows = db.execute(
        """SELECT t.*, COUNT(v.id) AS views24
           FROM tests t
           LEFT JOIN view_events v
             ON v.test_id = t.id
            AND v.viewed_at >= datetime('now', '+9 hours', '-24 hours')
           WHERE t.visible = 1
           GROUP BY t.id
           ORDER BY views24 DESC, t.views DESC
           LIMIT ?""",
        (limit,),
    ).fetchall()
    return rows


def _new(limit=10):
    db = get_db()
    return db.execute(
        "SELECT * FROM tests WHERE visible=1 ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()


def _result_count(test_id):
    db = get_db()
    return db.execute(
        "SELECT COUNT(*) FROM results WHERE test_id=?", (test_id,)
    ).fetchone()[0]


def _comment_count(test_id):
    db = get_db()
    return db.execute(
        "SELECT COUNT(*) FROM comments WHERE test_id=? AND visible=1", (test_id,)
    ).fetchone()[0]


@bp.route("/")
def home():
    db = get_db()
    ids = [r["id"] for r in db.execute(
        "SELECT id FROM tests WHERE visible=1").fetchall()]
    random_test = None
    if ids:
        tid = random.choice(ids)
        random_test = db.execute(
            "SELECT * FROM tests WHERE id=?", (tid,)).fetchone()
    return render_template(
        "home.html",
        random_test=random_test,
        new_tests=_new(10),
        popular=_popular(10),
        categories=CATEGORIES,
        result_count=_result_count(random_test["id"]) if random_test else 0,
        adsense=config.ADSENSE_CLIENT_ID,
    )


@bp.route("/t/<int:test_id>")
def test_detail(test_id):
    db = get_db()
    t = db.execute(
        "SELECT * FROM tests WHERE id=? AND visible=1", (test_id,)).fetchone()
    if not t:
        abort(404)
    db.execute("UPDATE tests SET views = views + 1 WHERE id=?", (test_id,))
    db.execute("INSERT INTO view_events (test_id) VALUES (?)", (test_id,))
    db.commit()
    comments = db.execute(
        "SELECT * FROM comments WHERE test_id=? AND visible=1 ORDER BY id DESC LIMIT 50",
        (test_id,),
    ).fetchall()
    return render_template(
        "test.html",
        t=t,
        result_count=_result_count(test_id),
        comment_count=_comment_count(test_id),
        comments=comments,
        animals=ANIMALS,
        categories=CATEGORIES,
        adsense=config.ADSENSE_CLIENT_ID,
    )


@bp.route("/t/<int:test_id>/play", methods=["POST"])
def play(test_id):
    db = get_db()
    t = db.execute(
        "SELECT * FROM tests WHERE id=? AND visible=1", (test_id,)).fetchone()
    if not t:
        abort(404)
    name = (request.form.get("name") or "").strip()[:20]
    if not name:
        return redirect(url_for("main.test_detail", test_id=test_id))
    results = db.execute(
        "SELECT text FROM results WHERE test_id=?", (test_id,)).fetchall()
    if not results:
        abort(404)
    text = random.choice(results)["text"].replace("{name}", name)
    db.execute("UPDATE tests SET views = views + 1 WHERE id=?", (test_id,))
    db.execute("INSERT INTO view_events (test_id) VALUES (?)", (test_id,))
    db.commit()
    comments = db.execute(
        "SELECT * FROM comments WHERE test_id=? AND visible=1 ORDER BY id DESC LIMIT 50",
        (test_id,),
    ).fetchall()
    return render_template(
        "test.html",
        t=t,
        result_count=len(results),
        comment_count=_comment_count(test_id),
        comments=comments,
        animals=ANIMALS,
        categories=CATEGORIES,
        adsense=config.ADSENSE_CLIENT_ID,
        played_name=name,
        played_result=text,
    )


@bp.route("/t/<int:test_id>/vote", methods=["POST"])
def vote(test_id):
    db = get_db()
    t = db.execute(
        "SELECT * FROM tests WHERE id=? AND visible=1", (test_id,)).fetchone()
    if not t:
        abort(404)
    kind = request.form.get("kind")
    voted = session.setdefault("voted", {})
    if str(test_id) in voted:
        return redirect(url_for("main.test_detail", test_id=test_id))
    if kind == "like":
        db.execute("UPDATE tests SET likes = likes + 1 WHERE id=?", (test_id,))
    elif kind == "dislike":
        db.execute("UPDATE tests SET dislikes = dislikes + 1 WHERE id=?", (test_id,))
    else:
        abort(400)
    db.commit()
    voted[str(test_id)] = kind
    session["voted"] = voted
    return redirect(url_for("main.test_detail", test_id=test_id))


@bp.route("/t/<int:test_id>/comment", methods=["POST"])
def comment(test_id):
    db = get_db()
    t = db.execute(
        "SELECT * FROM tests WHERE id=? AND visible=1", (test_id,)).fetchone()
    if not t:
        abort(404)
    nickname = (request.form.get("nickname") or "익명").strip()[:20] or "익명"
    animal = request.form.get("animal") or "냥냥이"
    if animal not in ANIMALS:
        animal = "냥냥이"
    body = (request.form.get("body") or "").strip()
    if not body or len(body) > 200:
        return redirect(url_for("main.test_detail", test_id=test_id))
    if contains_banned(body) or contains_banned(nickname):
        return redirect(url_for("main.test_detail", test_id=test_id))
    db.execute(
        "INSERT INTO comments (test_id, nickname, animal, body) VALUES (?,?,?,?)",
        (test_id, nickname, animal, body),
    )
    db.commit()
    return redirect(url_for("main.test_detail", test_id=test_id))


@bp.route("/report", methods=["POST"])
def report():
    db = get_db()
    target_type = request.form.get("target_type")
    try:
        target_id = int(request.form.get("target_id"))
    except (TypeError, ValueError):
        abort(400)
    reason = (request.form.get("reason") or "").strip()[:200]
    if target_type not in ("test", "comment"):
        abort(400)
    db.execute(
        "INSERT INTO reports (target_type, target_id, reason) VALUES (?,?,?)",
        (target_type, target_id, reason),
    )
    if target_type == "comment":
        db.execute(
            "UPDATE comments SET reports = reports + 1 WHERE id=?", (target_id,))
    db.commit()
    return redirect(request.referrer or url_for("main.home"))


@bp.route("/create", methods=["GET", "POST"])
def create():
    if request.method == "GET":
        return render_template("create.html", categories=CATEGORIES)
    title = (request.form.get("title") or "").strip()[:100]
    description = (request.form.get("description") or "").strip()[:500]
    category = request.form.get("category") or "깨알테스트"
    author = (request.form.get("author") or "익명").strip()[:20] or "익명"
    raw = request.form.get("results") or ""
    results = [line.strip() for line in raw.splitlines() if line.strip()]
    if category not in CATEGORIES:
        category = "깨알테스트"
    if not title or len(results) < 10:
        return render_template(
            "create.html",
            categories=CATEGORIES,
            error="제목과 결과 문구 10개 이상이 필요합니다.",
            title=title, description=description, category=category,
            author=author, results=raw,
        )
    if contains_banned(title) or contains_banned(description) or any(
        contains_banned(r) for r in results
    ):
        return render_template(
            "create.html",
            categories=CATEGORIES,
            error="금지어가 포함되어 있습니다.",
            title=title, description=description, category=category,
            author=author, results=raw,
        )
    db = get_db()
    cur = db.execute(
        "INSERT INTO tests (title, description, category, author) VALUES (?,?,?,?)",
        (title, description, category, author),
    )
    tid = cur.lastrowid
    for r in results:
        db.execute("INSERT INTO results (test_id, text) VALUES (?,?)", (tid, r))
    db.commit()
    return redirect(url_for("main.test_detail", test_id=tid))


@bp.route("/c/<category>")
def category_list(category):
    if category not in CATEGORIES:
        abort(404)
    db = get_db()
    tests = db.execute(
        "SELECT * FROM tests WHERE visible=1 AND category=? ORDER BY id DESC LIMIT 50",
        (category,),
    ).fetchall()
    return render_template(
        "list.html", heading=category, tests=tests, categories=CATEGORIES,
        adsense=config.ADSENSE_CLIENT_ID,
    )


@bp.route("/search")
def search():
    q = (request.args.get("q") or "").strip()
    db = get_db()
    tests = []
    if q:
        like = f"%{q}%"
        tests = db.execute(
            "SELECT * FROM tests WHERE visible=1 AND (title LIKE ? OR description LIKE ?) ORDER BY id DESC LIMIT 50",
            (like, like),
        ).fetchall()
    return render_template(
        "list.html", heading=f"검색: {q}", tests=tests, categories=CATEGORIES,
        adsense=config.ADSENSE_CLIENT_ID, q=q,
    )


@bp.route("/privacy.html")
def privacy():
    return render_template(
        "privacy.html", categories=CATEGORIES, contact=config.CONTACT_EMAIL)
