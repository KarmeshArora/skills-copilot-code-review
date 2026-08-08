"""
Announcement endpoints for the High School Management System API

Announcements are stored in the database and shown to all visitors while they
are active. Managing announcements (create/update/delete) requires an
authenticated teacher account.
"""

import logging
from datetime import date
from typing import Any, Dict, List, Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, field_validator

from ..database import announcements_collection, teachers_collection

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


class AnnouncementPayload(BaseModel):
    """Request body for creating or updating an announcement."""

    message: str
    expiration_date: str
    start_date: Optional[str] = None

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Message cannot be empty")
        return value.strip()

    @field_validator("expiration_date")
    @classmethod
    def expiration_is_valid_date(cls, value: str) -> str:
        _validate_iso_date(value, "expiration_date")
        return value

    @field_validator("start_date")
    @classmethod
    def start_is_valid_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        _validate_iso_date(value, "start_date")
        return value


def _validate_iso_date(value: str, field_name: str) -> None:
    """Validate an ISO date string (YYYY-MM-DD).

    Raises ValueError so pydantic reports a clean 422 validation error.
    """
    try:
        date.fromisoformat(value)
    except (ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid date (YYYY-MM-DD)")


def _require_teacher(teacher_username: Optional[str]) -> Dict[str, Any]:
    """Ensure the request comes from a valid teacher, or raise 401."""
    if not teacher_username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")

    teacher = teachers_collection.find_one({"_id": teacher_username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid teacher credentials")

    return teacher


def _serialize(announcement: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a stored announcement document into a JSON-friendly dict."""
    return {
        "id": str(announcement["_id"]),
        "message": announcement.get("message", ""),
        "start_date": announcement.get("start_date"),
        "expiration_date": announcement.get("expiration_date"),
        "created_by": announcement.get("created_by"),
    }


def _to_object_id(announcement_id: str) -> ObjectId:
    """Convert a string id to an ObjectId, raising 404 when it is malformed."""
    try:
        return ObjectId(announcement_id)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=404, detail="Announcement not found")


def _validate_date_order(start_date: Optional[str], expiration_date: str) -> None:
    """Ensure the expiration date is not before the start date."""
    if start_date and expiration_date < start_date:
        raise HTTPException(
            status_code=422,
            detail="Expiration date cannot be before the start date"
        )


@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """
    Get all currently active announcements for public display.

    An announcement is active when it has not expired and, if a start date is
    set, that start date is not in the future.
    """
    today = date.today().isoformat()
    query = {
        "expiration_date": {"$gte": today},
        "$or": [
            {"start_date": None},
            {"start_date": {"$exists": False}},
            {"start_date": {"$lte": today}},
        ],
    }

    announcements = [
        _serialize(doc)
        for doc in announcements_collection.find(query).sort("expiration_date", 1)
    ]
    return announcements


@router.get("/all", response_model=List[Dict[str, Any]])
def get_all_announcements(
    teacher_username: Optional[str] = Query(None)
) -> List[Dict[str, Any]]:
    """Get every announcement (active or expired) - requires authentication."""
    _require_teacher(teacher_username)

    announcements = [
        _serialize(doc)
        for doc in announcements_collection.find().sort("expiration_date", -1)
    ]
    return announcements


@router.post("", response_model=Dict[str, Any])
@router.post("/", response_model=Dict[str, Any])
def create_announcement(
    payload: AnnouncementPayload,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Create a new announcement - requires authentication."""
    teacher = _require_teacher(teacher_username)
    _validate_date_order(payload.start_date, payload.expiration_date)

    document = {
        "message": payload.message,
        "start_date": payload.start_date,
        "expiration_date": payload.expiration_date,
        "created_by": teacher["_id"],
    }

    try:
        result = announcements_collection.insert_one(document)
    except Exception:
        logger.exception("Failed to create announcement")
        raise HTTPException(
            status_code=500, detail="Failed to create announcement")

    document["_id"] = result.inserted_id
    return _serialize(document)


@router.put("/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(
    announcement_id: str,
    payload: AnnouncementPayload,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Update an existing announcement - requires authentication."""
    _require_teacher(teacher_username)
    _validate_date_order(payload.start_date, payload.expiration_date)

    object_id = _to_object_id(announcement_id)

    update = {
        "message": payload.message,
        "start_date": payload.start_date,
        "expiration_date": payload.expiration_date,
    }

    try:
        result = announcements_collection.update_one(
            {"_id": object_id}, {"$set": update})
    except Exception:
        logger.exception("Failed to update announcement %s", announcement_id)
        raise HTTPException(
            status_code=500, detail="Failed to update announcement")

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    updated = announcements_collection.find_one({"_id": object_id})
    if not updated:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return _serialize(updated)


@router.delete("/{announcement_id}")
def delete_announcement(
    announcement_id: str,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, str]:
    """Delete an announcement - requires authentication."""
    _require_teacher(teacher_username)

    object_id = _to_object_id(announcement_id)

    try:
        result = announcements_collection.delete_one({"_id": object_id})
    except Exception:
        logger.exception("Failed to delete announcement %s", announcement_id)
        raise HTTPException(
            status_code=500, detail="Failed to delete announcement")

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    return {"message": "Announcement deleted"}
