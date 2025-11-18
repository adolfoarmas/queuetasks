from locust import HttpUser, task, between
import uuid

class User(HttpUser):
    wait_time = between(0.1, 0.5)

    """
    @task(3)
    def create_user(self):
        unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
        unique_name = f"User_{uuid.uuid4().hex[:6]}"
        
        self.client.post(
            "/users/",
            json={"email": unique_email, "name": unique_name}
        )
    """
    
    @task(1)
    def notify_all_users(self):
        self.client.post(
            "/notifications/notify_all/",
            params={
                "title": "Load Test Notification",
                "message": f"Test message from load test {uuid.uuid4().hex[:8]}"
            }
        )

