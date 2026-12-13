from fastapi import HTTPException


def user_data(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def require_role(actor, *roles):
    if actor.role not in roles:
        raise HTTPException(403, " or ".join(roles) + " role required")
