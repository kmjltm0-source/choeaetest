"""최애테스트 설정. 비밀값은 모두 환경변수로 주입한다.
코드 안에 비밀번호·API 키·개인정보를 하드코딩하지 않는다.
"""
import os
import secrets

# 미설정 시 실행마다 무작위 생성 (세션은 재시작 시 무효화됨). 운영에서는 환경변수로 고정할 것.
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
DATABASE = os.path.join(os.path.dirname(__file__), "data", "app.db")

# 관리자 비밀번호: 환경변수로만 설정한다. 미설정 시 관리자 로그인은 항상 실패한다.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

# 애드센스: 승인 전에는 비워둔다. 승인 후 ca-pub-XXXXXXXXXXXXXXXX 형식으로 채운다.
ADSENSE_CLIENT_ID = os.environ.get("ADSENSE_CLIENT_ID", "")
ADSENSE_SLOT_RESULT = os.environ.get("ADSENSE_SLOT_RESULT", "")
ADSENSE_SLOT_LIST = os.environ.get("ADSENSE_SLOT_LIST", "")

SITE_NAME = "최애테스트"
# 문의 이메일: 환경변수로 설정한다 (예: contact@example.com — 사용자 확정 후 입력).
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "")
# 카카오 공유 JS 키: 환경변수로만 설정. 미설정 시 공유 버튼은 기기 공유/링크 복사로 동작.
KAKAO_JS_KEY = os.environ.get("KAKAO_JS_KEY", "")
