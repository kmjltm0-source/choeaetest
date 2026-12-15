"""실행: .venv/bin/python run.py  (기본 http://127.0.0.1:5001)
처음 실행 전 시드 테스트를 넣으려면:
    .venv/bin/python -c "from app.seed import seed; seed()"
앱 기동 시 빈 DB면 시드가 자동 입력된다.
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
