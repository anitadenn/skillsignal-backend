import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

DEFAULT_DATABASE_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "newsletter.sqlite3"
)
DATABASE_PATH = Path(
    os.environ.get("SKILLSIGNAL_NEWSLETTER_DB", str(DEFAULT_DATABASE_PATH))
).expanduser()
EMAIL_PATTERN = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9]"
    r"(?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.IGNORECASE,
)


class NewsletterSubscription(BaseModel):
    email: str


@router.post("/newsletter")
def subscribe_to_newsletter(subscription: NewsletterSubscription):
    email = subscription.email.strip().lower()
    if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")

    try:
        DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(DATABASE_PATH, timeout=5)) as connection:
            with connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS newsletter_subscribers (
                        email TEXT PRIMARY KEY,
                        subscribed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                connection.execute(
                    "INSERT INTO newsletter_subscribers (email) VALUES (?)",
                    (email,),
                )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="This email is already on the signup list.",
        ) from exc
    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(
            status_code=503,
            detail="The signup could not be saved. Please try again later.",
        ) from exc

    return {
        "status": "subscribed",
        "message": (
            "Thanks for joining. This demo stores your signup locally; "
            "newsletter email delivery is not configured."
        ),
    }
