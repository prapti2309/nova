from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.schema import UsageRecord, User, UserSettings

router = APIRouter(prefix="/api/v1", tags=["settings-usage"])


class UpdateSettingsReq(BaseModel):
    theme: str = Field(pattern="^(system|light|dark)$")


@router.get("/settings")
def get_settings_route(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    us = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    return {"theme": us.theme if us else "system"}


@router.patch("/settings")
def update_settings_route(payload: UpdateSettingsReq, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    us = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not us:
        us = UserSettings(user_id=user.id, theme=payload.theme)
        db.add(us)
    else:
        us.theme = payload.theme
    db.commit()
    return {"theme": us.theme}


@router.get("/usage")
def get_usage(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = db.query(UsageRecord).filter(UsageRecord.user_id == user.id).first()
    return {
        "requests_count": rec.requests_count if rec else 0,
        "documents_count": rec.documents_count if rec else 0,
    }
