from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Brand, Task


class BrandAPITests(APITestCase):
    def setUp(self):
        self.brand_a = Brand.objects.create(name="Acme")
        self.brand_b = Brand.objects.create(name="Beta")
        self.list_url = reverse("brand-list")

    def test_list_brands(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    def test_retrieve_brand(self):
        url = reverse("brand-detail", args=[self.brand_a.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Acme")

    def test_create_brand(self):
        response = self.client.post(self.list_url, {"name": "Gamma"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Gamma")
        self.assertIn("task_count", response.data)

    def test_prevent_duplicate_brand_name_case_insensitive(self):
        response = self.client.post(self.list_url, {"name": "acme"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_update_brand(self):
        url = reverse("brand-detail", args=[self.brand_a.id])
        response = self.client.put(url, {"name": "Acme Updated"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.brand_a.refresh_from_db()
        self.assertEqual(self.brand_a.name, "Acme Updated")

    def test_partial_update_brand(self):
        url = reverse("brand-detail", args=[self.brand_a.id])
        response = self.client.patch(url, {"name": "Acme Patch"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.brand_a.refresh_from_db()
        self.assertEqual(self.brand_a.name, "Acme Patch")

    def test_delete_brand(self):
        url = reverse("brand-detail", args=[self.brand_b.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Brand.objects.filter(pk=self.brand_b.pk).exists())

    def test_search_brands_by_name(self):
        response = self.client.get(self.list_url, {"search": "acm"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [item["name"] for item in response.data["results"]]
        self.assertEqual(names, ["Acme"])

    def test_order_brands_by_name_desc(self):
        response = self.client.get(self.list_url, {"ordering": "-name"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [item["name"] for item in response.data["results"]]
        self.assertEqual(names, ["Beta", "Acme"])

    def test_brand_task_count(self):
        Task.objects.create(
            brand=self.brand_a,
            task_name="Homepage",
            given_at=timezone.now(),
        )
        response = self.client.get(reverse("brand-detail", args=[self.brand_a.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["task_count"], 1)
