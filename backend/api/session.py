import re
from secrets import token_urlsafe

from fastapi import Request, Response

from settings import SECURE_COOKIE


def browser_session(request: Request, response: Response) -> str:
    secure = SECURE_COOKIE or request.url.scheme == "https"
    name = "__Host-nyra_session" if secure else "nyra_session"
    session_id = request.cookies.get(name, "")
    if re.fullmatch(r"[A-Za-z0-9_-]{43}", session_id):
        return session_id

    session_id = token_urlsafe(32)
    response.set_cookie(
        name,
        session_id,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=30 * 24 * 60 * 60,
    )
    return session_id
