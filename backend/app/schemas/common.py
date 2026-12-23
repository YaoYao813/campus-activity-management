from typing import Any

from app.core.time import fmt
from app.models.user import User


def user_to_dict(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "role": user.role,
        "created_at": fmt(user.created_at),
    }
