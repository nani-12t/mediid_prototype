from fastapi import HTTPException


def user_data(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def require_role(actor, role):
    if actor.role != role:
        raise HTTPException(403, role + " role required")
