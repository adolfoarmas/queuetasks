from celery import Celery
import os
from .database import SessionLocal, engine, Base
from . import crud, schemas, models

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "app",
    broker=redis_url,
    backend=redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Initialize database tables
Base.metadata.create_all(bind=engine)

@celery_app.task
def send_notification(user_id: int, title: str, message: str):
    """Example task: send a notification to a user."""
    print(f"Sending notification to user {user_id}: {title} - {message}")
    return {"user_id": user_id, "title": title, "status": "sent"}

@celery_app.task
def notify_all_users_task(title: str, message: str):
    """Async task to notify all users."""
    db = SessionLocal()
    try:
        users = crud.get_users(db)
        created_count = 0
        
        for user in users:
            notification = schemas.NotificationCreate(
                user_id=user.id,
                title=title,
                message=message
            )
            crud.create_notification(db, notification)
            created_count += 1
        
        result = {
            "status": "completed",
            "notifications_created": created_count,
            "title": title,
            "message": message
        }
        print(f"Notified {created_count} users with title: {title}")
        return result
    finally:
        db.close()
