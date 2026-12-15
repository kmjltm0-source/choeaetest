"""관리자 화면: 세션 로그인(비밀번호) 후 테스트 숨김/삭제, 댓글 삭제, 신고 처리."""
from flask import Blueprint, redirect, render_template, request, session, url_for

import config
from app.db import get_db

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _authed():
    return session.get("admin") is True


@bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if request.form.get("password") == config.ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin.index"))
        return render_template("admin.html", error="비밀번호가 틀렸습니다.")
    if not _authed():
        return render_template("admin.html", login=True)
    db = get_db()
    tests = db.execute("SELECT * FROM tests ORDER BY id DESC LIMIT 100").fetchall()
    comments = db.execute(
        "SELECT * FROM comments ORDER BY id DESC LIMIT 100").fetchall()
    reports = db.execute(
        "SELECT * FROM reports WHERE handled=0 ORDER BY id DESC").fetchall()
    return render_template(
        "admin.html", tests=tests, comments=comments, reports=reports)


@bp.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("main.home"))


@bp.route("/test/<int:test_id>/toggle", methods=["POST"])
def toggle_test(test_id):
    if not _authed():
        return redirect(url_for("admin.index"))
    db = get_db()
    db.execute(
        "UPDATE tests SET visible = 1 - visible WHERE id=?", (test_id,))
    db.commit()
    return redirect(url_for("admin.index"))


@bp.route("/test/<int:test_id>/delete", methods=["POST"])
def delete_test(test_id):
    if not _authed():
        return redirect(url_for("admin.index"))
    db = get_db()
    db.execute("DELETE FROM results WHERE test_id=?", (test_id,))
    db.execute("DELETE FROM comments WHERE test_id=?", (test_id,))
    db.execute("DELETE FROM view_events WHERE test_id=?", (test_id,))
    db.execute("DELETE FROM tests WHERE id=?", (test_id,))
    db.commit()
    return redirect(url_for("admin.index"))


@bp.route("/comment/<int:comment_id>/delete", methods=["POST"])
def delete_comment(comment_id):
    if not _authed():
        return redirect(url_for("admin.index"))
    db = get_db()
    db.execute("UPDATE comments SET visible=0 WHERE id=?", (comment_id,))
    db.commit()
    return redirect(url_for("admin.index"))


@bp.route("/report/<int:report_id>/handle", methods=["POST"])
def handle_report(report_id):
    if not _authed():
        return redirect(url_for("admin.index"))
    db = get_db()
    db.execute("UPDATE reports SET handled=1 WHERE id=?", (report_id,))
    db.commit()
    return redirect(url_for("admin.index"))
