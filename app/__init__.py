"""Flask 앱 팩토리."""
import os

from flask import Flask

import config
from app import admin, routes
from app.db import close_db, get_db


def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), "..", "templates"),
        static_folder=os.path.join(os.path.dirname(__file__), "..", "static"),
    )
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.teardown_appcontext(close_db)

    app.register_blueprint(routes.bp)
    app.register_blueprint(admin.bp)

    @app.context_processor
    def inject_config():
        return {"site_name": config.SITE_NAME, "kakao_js_key": config.KAKAO_JS_KEY}

    with app.app_context():
        get_db()  # 스키마 생성
        try:
            from app.seed import seed

            seed()  # 빈 DB면 시드 테스트 10개 자동 입력 (무료 티어 임시 디스크 대응)
        except Exception as exc:  # noqa: BLE001 - 시드 실패해도 앱은 뜬다
            app.logger.warning("seed skipped: %s", exc)
    return app
