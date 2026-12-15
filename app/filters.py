"""간단한 금지어 필터 (댓글/테스트 내용용)."""

BANNED = [
    "시발", "씨발", "병신", "지랄", "개새끼", "미친놈", "미친년",
    "fuck", "shit", "bitch",
]

ANIMALS = [
    "냥냥이", "멍멍이", "토깽이", "곰돌이", "삐약이", "개굴이",
    "펭펭이", "햄찌", "유령이", "복숭아", "호랭이", "코알라",
]


def contains_banned(text):
    low = (text or "").lower()
    return any(w in low for w in BANNED)
