import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.main import app, get_db
from app import models, schemas, crud
from fastapi.testclient import TestClient

# Setup test database (in-memory SQLite)
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


class TestUserCRUD:
    """Test user CRUD operations directly"""

    def setup_method(self):
        """Setup test database before each test"""
        Base.metadata.create_all(bind=engine)

    def teardown_method(self):
        """Cleanup test database after each test"""
        Base.metadata.drop_all(bind=engine)

    def test_create_user(self):
        """Test creating a user"""
        db = TestingSessionLocal()
        user_data = schemas.UserCreate(email="alice@example.com", name="Alice")
        user = crud.create_user(db, user_data)

        assert user.id is not None
        assert user.email == "alice@example.com"
        assert user.name == "Alice"
        assert user.created_at is not None
        db.close()

    def test_get_user(self):
        """Test retrieving a user by ID"""
        db = TestingSessionLocal()
        user_data = schemas.UserCreate(email="bob@example.com", name="Bob")
        created_user = crud.create_user(db, user_data)

        retrieved_user = crud.get_user(db, created_user.id)
        assert retrieved_user is not None
        assert retrieved_user.id == created_user.id
        assert retrieved_user.email == "bob@example.com"
        assert retrieved_user.name == "Bob"
        db.close()

    def test_get_user_by_email(self):
        """Test retrieving a user by email"""
        db = TestingSessionLocal()
        user_data = schemas.UserCreate(email="charlie@example.com", name="Charlie")
        crud.create_user(db, user_data)

        user = crud.get_user_by_email(db, "charlie@example.com")
        assert user is not None
        assert user.email == "charlie@example.com"
        assert user.name == "Charlie"
        db.close()

    def test_get_nonexistent_user(self):
        """Test retrieving a user that doesn't exist"""
        db = TestingSessionLocal()
        user = crud.get_user(db, 999)
        assert user is None
        db.close()

    def test_get_users_list(self):
        """Test listing multiple users"""
        db = TestingSessionLocal()
        user1 = crud.create_user(db, schemas.UserCreate(email="user1@example.com", name="User1"))
        user2 = crud.create_user(db, schemas.UserCreate(email="user2@example.com", name="User2"))
        user3 = crud.create_user(db, schemas.UserCreate(email="user3@example.com", name="User3"))

        users = crud.get_users(db, skip=0, limit=100)
        assert len(users) == 3
        assert users[0].id == user1.id
        assert users[1].id == user2.id
        assert users[2].id == user3.id
        db.close()

    def test_get_users_with_pagination(self):
        """Test listing users with pagination"""
        db = TestingSessionLocal()
        for i in range(5):
            crud.create_user(db, schemas.UserCreate(email=f"user{i}@example.com", name=f"User{i}"))

        users = crud.get_users(db, skip=0, limit=2)
        assert len(users) == 2

        users = crud.get_users(db, skip=2, limit=2)
        assert len(users) == 2
        db.close()


class TestUserAPI:
    """Test user API endpoints"""

    def setup_method(self):
        """Setup test database before each test"""
        Base.metadata.create_all(bind=engine)

    def teardown_method(self):
        """Cleanup test database after each test"""
        Base.metadata.drop_all(bind=engine)

    def test_create_user_api(self):
        """Test POST /users/ endpoint"""
        response = client.post(
            "/users/",
            json={"email": "alice@example.com", "name": "Alice"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "alice@example.com"
        assert data["name"] == "Alice"
        assert "id" in data
        assert "created_at" in data

    def test_create_duplicate_user(self):
        """Test creating a user with duplicate email"""
        client.post(
            "/users/",
            json={"email": "duplicate@example.com", "name": "First"}
        )
        response = client.post(
            "/users/",
            json={"email": "duplicate@example.com", "name": "Second"}
        )
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"]

    def test_get_user_api(self):
        """Test GET /users/{user_id} endpoint"""
        create_response = client.post(
            "/users/",
            json={"email": "gettest@example.com", "name": "Get Test"}
        )
        user_id = create_response.json()["id"]

        response = client.get(f"/users/{user_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == user_id
        assert data["email"] == "gettest@example.com"
        assert data["name"] == "Get Test"

    def test_get_nonexistent_user_api(self):
        """Test GET /users/{user_id} for nonexistent user"""
        response = client.get("/users/999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    def test_list_users_api(self):
        """Test GET /users/ endpoint"""
        client.post("/users/", json={"email": "user1@example.com", "name": "User1"})
        client.post("/users/", json={"email": "user2@example.com", "name": "User2"})

        response = client.get("/users/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["email"] == "user1@example.com"
        assert data[1]["email"] == "user2@example.com"

    def test_list_users_pagination_api(self):
        """Test GET /users/ with pagination"""
        for i in range(5):
            client.post("/users/", json={"email": f"user{i}@example.com", "name": f"User{i}"})

        response = client.get("/users/?skip=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

        response = client.get("/users/?skip=2&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
