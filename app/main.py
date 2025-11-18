from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from . import models, schemas, crud
from .database import SessionLocal, engine, Base
from .worker import notify_all_users_task

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Notification API",
    description="API to register users and send notifications asychonously",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Users endpoints
@app.post("/users/", response_model=schemas.UserRead, tags=["Users"], summary="Create a new user", description="Create a new user with email and optional name")
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = crud.get_user_by_email(db, user.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_user(db, user)

@app.get("/users/", response_model=List[schemas.UserRead], tags=["Users"], summary="List all users", description="Retrieve a paginated list of users")
def list_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_users(db, skip=skip, limit=limit)

@app.get("/users/{user_id}", response_model=schemas.UserRead, tags=["Users"], summary="Get user by ID", description="Retrieve specific users by ID")
def read_user(user_id: int, db: Session = Depends(get_db)):
    db_user = crud.get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user

# Notifications endpoints
@app.post("/notifications/", response_model=schemas.NotificationRead, tags=["Notifications"], summary="Create notification", description="Create a notification for a specific user")
def create_notification(notification: schemas.NotificationCreate, db: Session = Depends(get_db)):
    user = crud.get_user(db, notification.user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return crud.create_notification(db, notification)

@app.post("/notifications/notify_all/", tags=["Notifications"], summary="Notify all users", description="Send a notification to all users(asynchronously")
def notify_all_users(title: str, message: str, db: Session = Depends(get_db)):
    task = notify_all_users_task.delay(title=title, message=message)
    return {"task_id": task.id, "status": "Task queued for processing"}

@app.get("/users/{user_id}/notifications", response_model=List[schemas.NotificationRead], tags=["Notifications"], summary="Get user notifications", description="Retrieve all notifications for a specific user")
def list_notifications(user_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return crud.get_notifications_for_user(db, user_id, skip=skip, limit=limit)

@app.post("/notifications/{notification_id}/read", response_model=schemas.NotificationRead, tags=["Notifications"], summary="Mark notification as read", description="Mark a specific notification as read")
def mark_read(notification_id: int, db: Session = Depends(get_db)):
    n = crud.mark_notification_read(db, notification_id)
    if n is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return n
