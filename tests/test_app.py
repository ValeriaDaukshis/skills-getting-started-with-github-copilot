"""
Tests for Mergington High School Activities API

Uses the AAA (Arrange-Act-Assert) pattern for test structure.
"""

import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


@pytest.fixture
def client():
    """Fixture providing a TestClient for the FastAPI app"""
    return TestClient(app)


@pytest.fixture
def reset_activities():
    """Fixture to reset activities to known state before each test"""
    # Store original state
    original = {k: {"participants": v["participants"].copy()} for k, v in activities.items()}
    
    yield activities
    
    # Restore original state after test
    for activity_name in activities:
        activities[activity_name]["participants"] = original[activity_name]["participants"].copy()


class TestGetActivities:
    """Tests for GET /activities endpoint"""
    
    def test_get_activities_returns_all_activities(self, client):
        """Arrange: client ready
           Act: GET /activities
           Assert: returns 200 and all activities"""
        # Arrange
        expected_activities = ["Chess Club", "Programming Class", "Gym Class", "Basketball Team"]
        
        # Act
        response = client.get("/activities")
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        for activity in expected_activities:
            assert activity in data
    
    def test_get_activities_returns_activity_structure(self, client):
        """Arrange: client ready
           Act: GET /activities
           Assert: each activity has required fields"""
        # Arrange
        required_fields = ["description", "schedule", "max_participants", "participants"]
        
        # Act
        response = client.get("/activities")
        data = response.json()
        
        # Assert
        for activity_name, activity_data in data.items():
            for field in required_fields:
                assert field in activity_data, f"Missing field '{field}' in {activity_name}"


class TestSignup:
    """Tests for POST /activities/{activity_name}/signup endpoint"""
    
    def test_signup_success(self, client, reset_activities):
        """Arrange: new student email and activity
           Act: POST signup
           Assert: returns 200 and confirmation message"""
        # Arrange
        email = "newstudent@mergington.edu"
        activity = "Chess Club"
        
        # Act
        response = client.post(
            f"/activities/{activity}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 200
        assert "Signed up" in response.json()["message"]
        assert email in response.json()["message"]
    
    def test_signup_duplicate_rejected(self, client, reset_activities):
        """Arrange: student already signed up
           Act: POST signup with same email
           Assert: returns 400 error"""
        # Arrange
        email = "michael@mergington.edu"  # Already in Chess Club
        activity = "Chess Club"
        
        # Act
        response = client.post(
            f"/activities/{activity}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"]
    
    def test_signup_case_insensitive_email(self, client, reset_activities):
        """Arrange: signup with different email case variations
           Act: signup with lowercase then uppercase
           Assert: second attempt rejected (case-insensitive)"""
        # Arrange
        activity = "Programming Class"
        email_lower = "testuser@mergington.edu"
        email_upper = "TESTUSER@MERGINGTON.EDU"
        
        # Act - First signup with lowercase
        response1 = client.post(
            f"/activities/{activity}/signup",
            params={"email": email_lower}
        )
        
        # Act - Second signup with uppercase (same email, different case)
        response2 = client.post(
            f"/activities/{activity}/signup",
            params={"email": email_upper}
        )
        
        # Assert
        assert response1.status_code == 200
        assert response2.status_code == 400  # Should be rejected
    
    def test_signup_invalid_activity(self, client):
        """Arrange: non-existent activity name
           Act: POST signup
           Assert: returns 404"""
        # Arrange
        email = "student@mergington.edu"
        activity = "NonExistentActivity"
        
        # Act
        response = client.post(
            f"/activities/{activity}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 404
        assert "Activity not found" in response.json()["detail"]
    
    def test_signup_adds_participant_to_activity(self, client, reset_activities):
        """Arrange: new student and activity
           Act: POST signup then GET activities
           Assert: student appears in participants list"""
        # Arrange
        email = "newstudent@mergington.edu"
        activity = "Tennis Club"
        
        # Act
        client.post(f"/activities/{activity}/signup", params={"email": email})
        response = client.get("/activities")
        
        # Assert
        activities_data = response.json()
        assert email in activities_data[activity]["participants"]


class TestUnregister:
    """Tests for DELETE /activities/{activity_name}/unregister endpoint"""
    
    def test_unregister_success(self, client, reset_activities):
        """Arrange: student currently signed up
           Act: DELETE unregister
           Assert: returns 200 and confirmation message"""
        # Arrange
        email = "michael@mergington.edu"
        activity = "Chess Club"
        
        # Act
        response = client.delete(
            f"/activities/{activity}/unregister",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 200
        assert "Unregistered" in response.json()["message"]
    
    def test_unregister_removes_participant(self, client, reset_activities):
        """Arrange: student signed up
           Act: DELETE unregister then GET activities
           Assert: student removed from participants"""
        # Arrange
        email = "michael@mergington.edu"
        activity = "Chess Club"
        
        # Act
        client.delete(f"/activities/{activity}/unregister", params={"email": email})
        response = client.get("/activities")
        
        # Assert
        activities_data = response.json()
        assert email not in activities_data[activity]["participants"]
    
    def test_unregister_non_existent_participant(self, client, reset_activities):
        """Arrange: student not signed up
           Act: DELETE unregister
           Assert: returns 400"""
        # Arrange
        email = "notregistered@mergington.edu"
        activity = "Chess Club"
        
        # Act
        response = client.delete(
            f"/activities/{activity}/unregister",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 400
        assert "not registered" in response.json()["detail"]
    
    def test_unregister_case_insensitive_email(self, client, reset_activities):
        """Arrange: participant with lowercase, unregister with uppercase
           Act: DELETE unregister with different case
           Assert: returns 200 (case-insensitive match)"""
        # Arrange
        email_original = "student@mergington.edu"
        email_upper = "STUDENT@MERGINGTON.EDU"
        activity = "Programming Class"
        
        # First, add the student
        client.post(f"/activities/{activity}/signup", params={"email": email_original})
        
        # Act - Unregister with uppercase
        response = client.delete(
            f"/activities/{activity}/unregister",
            params={"email": email_upper}
        )
        
        # Assert
        assert response.status_code == 200
    
    def test_unregister_invalid_activity(self, client):
        """Arrange: non-existent activity
           Act: DELETE unregister
           Assert: returns 404"""
        # Arrange
        email = "student@mergington.edu"
        activity = "NonExistentActivity"
        
        # Act
        response = client.delete(
            f"/activities/{activity}/unregister",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 404
        assert "Activity not found" in response.json()["detail"]
