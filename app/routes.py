"""메인 라우트: 홈, 테스트 상세/플레이, 투표, 댓글, 신고, 만들기, 검색, 카테고리."""
import hashlib
import random

from flask import Blueprint, abort, redirect, render_template, request, session, url_for

import config
from app.db import get_db
from app.filters import ANIMALS, contains_banned
from app.seed import CATEGORIES

bp = Blueprint("main", __name__)

CATEGORY_EMOJI = {
    "깨알테스트": "🍬", "덕스팟": "📍", "덕능": "🏆", "월드컵": "⚔️",
    "깨임": "🎮", "심리테스트": "🧠", "MBTI": "🧩", "이름궁합": "💘",
    "오늘의 운세": "🔮", "나의장점": "✨", "깨썰": "💬",
}

_TITLE_EMOJI = [
    ("배경화면", "📱"), ("팬싸", "✍️"), ("통장", "💸"), ("엘리베이터", "🛗"),
    ("궁합", "💘"), ("운세", "🔮"), ("팔로우", "🔔"), ("플래카드", "🪧"),
    ("호칭", "🏷️"), ("덕질 유형", "💜"), ("에겐", "⚖️"), ("아우라", "🌈"),
    ("온도", "🌡️"), ("포지션", "🎤"), ("핑", "🫧"), ("동물", "🐾"),
    ("애착", "🧲"), ("플러팅", "😘"), ("능력고사", "📝"), ("티켓팅", "🎟️"),
    ("컴백", "🌙"), ("방에 왔다", "🧸"), ("덕친", "👯"), ("내년", "🎆"),
]


def _decorate(row):
    d = dict(row)
    d["emoji"] = next(
        (e for k, e in _TITLE_EMOJI if k in d["title"]),
        CATEGORY_EMOJI.get(d["category"], "💜"),
    )
    d["grad"] = d["id"] % 8
    d.setdefault("result_count", 0)
    d.setdefault("comment_count", 0)
    d.setdefault("views24", 0)
    return d


_SELECT = """SELECT t.*,
    (SELECT COUNT(*) FROM results r WHERE r.test_id=t.id) AS result_count,
    (SELECT COUNT(*) FROM comments c WHERE c.test_id=t.id AND c.visible=1) AS comment_count
    FROM tests t WHERE t.visible=1"""


def _popular(limit=10):
    db = get_db()
    rows = db.execute(
        """SELECT t.*,
           (SELECT COUNT(*) FROM results r WHERE r.test_id=t.id) AS result_count,
           (SELECT COUNT(*) FROM comments c WHERE c.test_id=t.id AND c.visible=1) AS comment_count,
           COUNT(v.id) AS views24
           FROM tests t
           LEFT JOIN view_events v
             ON v.test_id = t.id
            AND v.viewed_at >= datetime('now', '+9 hours', '-24 hours')
           WHERE t.visible = 1
           GROUP BY t.id
           ORDER BY views24 DESC, t.views DESC, t.likes DESC, t.id DESC
           LIMIT ?""",
        (limit,),
    ).fetchall()
    return [_decorate(r) for r in rows]


def _new(limit=12):
    db = get_db()
    rows = db.execute(_SELECT + " ORDER BY t.id DESC LIMIT ?", (limit,)).fetchall()
    return [_decorate(r) for r in rows]


def _all(limit=60):
    db = get_db()
    rows = db.execute(
        _SELECT + " ORDER BY t.views DESC, t.likes DESC, t.id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [_decorate(r) for r in rows]


def _category_counts():
    db = get_db()
    counts = {
        r["category"]: r["n"]
        for r in db.execute(
            "SELECT category, COUNT(*) AS n FROM tests WHERE visible=1 GROUP BY category"
        )
    }
    return [
        {"name": c, "emoji": CATEGORY_EMOJI.get(c, "💜"), "count": counts.get(c, 0)}
        for c in CATEGORIES
    ]


def _stats():
    db = get_db()
    row = db.execute(
        """SELECT (SELECT COUNT(*) FROM tests WHERE visible=1) AS tests,
                  (SELECT COALESCE(SUM(views),0) FROM tests WHERE visible=1) AS views,
                  (SELECT COALESCE(SUM(likes),0) FROM tests WHERE visible=1) AS likes,
                  (SELECT COUNT(*) FROM comments WHERE visible=1) AS comments,
                  (SELECT COUNT(*) FROM results) AS results"""
    ).fetchone()
    return dict(row)


def _recent_comments(limit=6):
    db = get_db()
    return db.execute(
        """SELECT c.*, t.title AS test_title FROM comments c
           JOIN tests t ON t.id=c.test_id
           WHERE c.visible=1 AND t.visible=1
           ORDER BY c.id DESC LIMIT ?""",
        (limit,),
    ).fetchall()


@bp.route("/")
def home():
    all_tests = _all(60)
    random_test = random.choice(all_tests) if all_tests else None
    by_cat = {}
    for t in all_tests:
        by_cat.setdefault(t["category"], []).append(t)

    def pick(cats, limit=8):
        out, seen = [], set()
        for c in cats:
            for t in by_cat.get(c, []):
                if t["id"] not in seen:
                    out.append(t)
                    seen.add(t["id"])
        return out[:limit]

    collections = [
        {"title": "💘 최애와 가까워지기", "desc": "최애가 내 배경화면을 봤다면? 상상만으로 심장 뛰는 테스트",
         "tests": pick(["덕스팟", "이름궁합", "깨알테스트"])},
        {"title": "🧠 심리·유형 테스트", "desc": "에겐·테토부터 애착 유형까지, 요즘 다 하는 그 테스트",
         "tests": pick(["심리테스트", "MBTI"])},
        {"title": "🔮 운세·궁합", "desc": "오늘 운세부터 내년 덕질 운세까지, 쓸데없이 구체적임",
         "tests": pick(["오늘의 운세", "이름궁합"])},
        {"title": "🏆 덕능·능력고사", "desc": "최애를 얼마나 아는지 등급으로 확인해봐",
         "tests": pick(["덕능", "덕스팟", "깨알테스트"])},
    ]
    collections = [c for c in collections if c["tests"]]
    return render_template(
        "home.html",
        random_test=random_test,
        new_tests=_new(12),
        popular=_popular(10),
        all_tests=all_tests,
        collections=collections,
        categories=CATEGORIES,
        category_counts=_category_counts(),
        stats=_stats(),
        recent_comments=_recent_comments(),
        adsense=config.ADSENSE_CLIENT_ID,
    )


def _result_extras(name, title, result):
    """이름+결과로 정해지는 재미 수치·태그·행운 아이템 (같은 이름이면 같은 값)."""
    h = int(hashlib.sha256(f"{name}|{title}|{result}".encode()).hexdigest(), 16)

    def pick(options, shift):
        return options[(h >> shift) % len(options)]

    meters = [
        ("설렘 지수", 62 + (h % 40)),
        ("캡처각", 58 + ((h >> 6) % 43)),
        ("덕친 공유각", 55 + ((h >> 12) % 46)),
        ("성덕 확률", 50 + ((h >> 18) % 51)),
    ]
    tags = []
    for shift, pool in [
        (3, ["#성덕예약", "#캡처각", "#덕친소환", "#심장폭격"]),
        (9, ["#최애바라기", "#평생팬", "#텅장주의", "#입덕완료"]),
        (15, ["#오늘도덕질", "#최애최고", "#팬심폭발", "#운명"]),
    ]:
        tags.append(pick(pool, shift))
    return {
        "score": 72 + (h % 30),
        "meters": meters,
        "tags": tags,
        "lucky_color": pick(["핫핑크", "보라", "하늘색", "민트", "노랑", "복숭아색"], 21),
        "lucky_item": pick(["응원봉", "최애 포카", "굿즈 인형", "플래카드", "앨범", "덕질 계정"], 24),
        "lucky_time": f"{(h >> 27) % 24}시 {(h >> 32) % 60:02d}분",
    }


def _render_test(test_id, played_name=None, played_result=None):
    db = get_db()
    row = db.execute(_SELECT + " AND t.id=?", (test_id,)).fetchone()
    if not row:
        abort(404)
    t = _decorate(row)
    comments = db.execute(
        "SELECT * FROM comments WHERE test_id=? AND visible=1 ORDER BY id DESC LIMIT 50",
        (test_id,),
    ).fetchall()
    related_rows = db.execute(
        _SELECT + " AND t.id<>? ORDER BY (t.category=?) DESC, t.views DESC, t.id DESC LIMIT 8",
        (test_id, t["category"]),
    ).fetchall()
    extras = (
        _result_extras(played_name, t["title"], played_result) if played_result else None
    )
    return render_template(
        "test.html",
        t=t,
        result_count=t["result_count"],
        comment_count=t["comment_count"],
        comments=comments,
        animals=ANIMALS,
        categories=CATEGORIES,
        category_counts=_category_counts(),
        related=[_decorate(r) for r in related_rows],
        popular=[p for p in _popular(6) if p["id"] != test_id][:5],
        extras=extras,
        adsense=config.ADSENSE_CLIENT_ID,
        played_name=played_name,
        played_result=played_result,
    )


@bp.route("/t/<int:test_id>")
def test_detail(test_id):
    db = get_db()
    t = db.execute(
        "SELECT id FROM tests WHERE id=? AND visible=1", (test_id,)).fetchone()
    if not t:
        abort(404)
    db.execute("UPDATE tests SET views = views + 1 WHERE id=?", (test_id,))
    db.execute("INSERT INTO view_events (test_id) VALUES (?)", (test_id,))
    db.commit()
    return _render_test(test_id)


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
    return _render_test(test_id, played_name=name, played_result=text)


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
        return render_template(
            "create.html", categories=CATEGORIES, category_counts=_category_counts(),
            popular=_popular(5),
        )
    title = (request.form.get("title") or "").strip()[:100]
    description = (request.form.get("description") or "").strip()[:500]
    category = request.form.get("category") or "깨알테스트"
    author = (request.form.get("author") or "익명").strip()[:20] or "익명"
    raw = request.form.get("results") or ""
    results = [line.strip() for line in raw.splitlines() if line.strip()]
    if category not in CATEGORIES:
        category = "깨알테스트"
    error = None
    if not title or len(results) < 10:
        error = "제목과 결과 문구 10개 이상이 필요합니다."
    elif contains_banned(title) or contains_banned(description) or any(
        contains_banned(r) for r in results
    ):
        error = "금지어가 포함되어 있습니다."
    if error:
        return render_template(
            "create.html", categories=CATEGORIES, category_counts=_category_counts(),
            popular=_popular(5), error=error, title=title, description=description,
            category=category, author=author, results=raw,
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
    rows = db.execute(
        _SELECT + " AND t.category=? ORDER BY t.views DESC, t.id DESC LIMIT 60",
        (category,),
    ).fetchall()
    return render_template(
        "list.html", heading=f"{CATEGORY_EMOJI.get(category, '💜')} {category}",
        subheading="이 카테고리 테스트를 전부 모아봤어. 이름만 넣으면 바로 결과!",
        tests=[_decorate(r) for r in rows], categories=CATEGORIES,
        category_counts=_category_counts(), popular=_popular(5),
        adsense=config.ADSENSE_CLIENT_ID,
    )


@bp.route("/search")
def search():
    q = (request.args.get("q") or "").strip()
    db = get_db()
    rows = []
    if q:
        like = f"%{q}%"
        rows = db.execute(
            _SELECT + " AND (t.title LIKE ? OR t.description LIKE ?) "
            "ORDER BY t.views DESC, t.id DESC LIMIT 60",
            (like, like),
        ).fetchall()
    return render_template(
        "list.html", heading=f"🔍 검색: {q}" if q else "🔍 테스트 검색",
        subheading=f"‘{q}’ 검색 결과 {len(rows)}개" if q else "궁금한 테스트를 검색해봐",
        tests=[_decorate(r) for r in rows], categories=CATEGORIES,
        category_counts=_category_counts(), popular=_popular(5),
        adsense=config.ADSENSE_CLIENT_ID, q=q,
    )


@bp.route("/privacy.html")
def privacy():
    return render_template(
        "privacy.html", categories=CATEGORIES, category_counts=_category_counts(),
        contact=config.CONTACT_EMAIL)
