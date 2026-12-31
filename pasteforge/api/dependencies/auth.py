import uuid
from typing import Annotated

from fastapi import Cookie, Depends, Response

from pasteforge.api.dependencies.services import token_service_dep, user_service_dep
from pasteforge.core.config import configs
from pasteforge.core.exceptions import AuthenticationError, ForbiddenError, InvalidTokenError
from pasteforge.models import User


async def jwt_cookie(access_token: Annotated[str, Cookie()], token_service: token_service_dep) -> uuid.UUID:
    if not access_token:
        raise InvalidTokenError("access", "Access token is missing.")

    return await token_service.validate_jwt_token(access_token, token_type="access")


async def get_authenticated_user(
    user_id: Annotated[uuid.UUID, Depends(jwt_cookie)], user_service: user_service_dep
) -> User | None:
    user = await user_service.get_user_by_id(user_id)
    if user is None:
        raise AuthenticationError("Authentication failed, invalid user.")
    return user


async def get_active_user(user: Annotated[User, Depends(get_authenticated_user)]) -> User | None:
    if not user.is_active:
        raise ForbiddenError("Inactive user account.")

    return user


async def get_optional_user(
    token_service: token_service_dep,
    user_service: user_service_dep,
    access_token: Annotated[str | None, Cookie()] = None,
) -> User | None:
    if access_token is None:
        return None

    user_id = await token_service.validate_jwt_token(access_token, token_type="access")
    user = await get_authenticated_user(user_id, user_service)
    active_user = await get_active_user(user)

    return active_user


active_user_dep = Annotated[User, Depends(get_active_user)]
optional_user_dep = Annotated[User | None, Depends(get_optional_user)]


def set_auth_cookies(response: Response, access_token: str, refresh_token: str, csrf_token: str) -> None:
    secure = not configs.DEBUG
    access_token_max_age = int(configs.ACCESS_TOKEN_EXPIRE.total_seconds())
    refresh_token_max_age = int(configs.REFRESH_TOKEN_EXPIRE.total_seconds())

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=secure,
        path="/api/v1/auth/refresh",
        max_age=refresh_token_max_age,
        samesite="lax",
    )
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=secure,
        path="/",
        max_age=access_token_max_age,
        samesite="lax",
    )
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        secure=secure,
        path="/",
        max_age=refresh_token_max_age,
        samesite="lax",
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(
        key="refresh_token", path="/api/v1/auth/refresh", secure=not configs.DEBUG, httponly=True, samesite="lax"
    )
    response.delete_cookie(key="access_token", path="/", secure=not configs.DEBUG, httponly=True, samesite="lax")
    response.delete_cookie(key="csrf_token", path="/", secure=not configs.DEBUG, httponly=False, samesite="lax")
