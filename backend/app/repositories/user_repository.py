
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_id(db: Session, user_id: int):
    return db.query(User).filter(
        User.id == user_id
    ).first()


def get_by_email(db: Session, email: str):
    return db.query(User).filter(
        User.email == email
    ).first()


def get_all_users(
    db: Session,
    skip: int = 0,
    limit: int = 50
):
    return (
        db.query(User)
        .order_by(User.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_user(db: Session, user_data: dict):
    user = User(**user_data)

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def update_user(
    db: Session,
    user_id: int,
    update_data: dict
):
    user = get_by_id(db, user_id)

    if user is None:
        return None

    for key, value in update_data.items():
        if hasattr(user, key):
            setattr(user, key, value)

    db.commit()
    db.refresh(user)

    return user
