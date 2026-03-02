from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class UserAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="harsh",
            email="harsh@example.com",
            password="wapxj380",
        )
        self.other_user = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="password123",
        )
        self.token = Token.objects.create(user=self.user)
        self.list_url = reverse("user-list")

    def authenticate(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    def test_create_user_signup(self):
        payload = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "strongpass123",
        }
        response = self.client.post(self.list_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_list_requires_auth(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_users_authenticated(self):
        self.authenticate()
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    def test_retrieve_self_allowed(self):
        self.authenticate()
        response = self.client.get(reverse("user-detail", args=[self.user.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "harsh")

    def test_retrieve_other_forbidden(self):
        self.authenticate()
        response = self.client.get(reverse("user-detail", args=[self.other_user.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_update_self(self):
        self.authenticate()
        payload = {"first_name": "Harsh", "last_name": "Jain"}
        response = self.client.patch(reverse("user-detail", args=[self.user.id]), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Harsh")

    def test_delete_self(self):
        self.authenticate()
        response = self.client.delete(reverse("user-detail", args=[self.user.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(pk=self.user.id).exists())

