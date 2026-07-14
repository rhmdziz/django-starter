import uuid
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from task.models import ImportJob, ExportJob

User = get_user_model()


class TaskJobStatusTests(APITestCase):
    def setUp(self):
        # Create a test admin user
        self.user = User.objects.create_user(
            email="admin_task@example.com",
            password="adminpassword123",
            full_name="Admin Task",
            phone_number="08123456789"
        )
        self.client.force_authenticate(user=self.user)

    def test_import_job_status_success(self):
        job = ImportJob.objects.create(
            status="COMPLETED",
            mode="ALL_OR_NOTHING",
            total_rows=10,
            processed_rows=10,
            created_by=self.user
        )
        url = reverse("task:import-status", kwargs={"pk": job.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["id"], str(job.id))
        self.assertEqual(response.data["data"]["status"], "COMPLETED")

    def test_import_job_status_not_found(self):
        url = reverse("task:import-status", kwargs={"pk": uuid.uuid4()})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_export_job_status_success(self):
        job = ExportJob.objects.create(
            status="COMPLETED",
            created_by=self.user
        )
        url = reverse("task:export-status", kwargs={"pk": job.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["id"], str(job.id))
        self.assertEqual(response.data["data"]["status"], "COMPLETED")

    def test_export_job_status_not_found(self):
        url = reverse("task:export-status", kwargs={"pk": uuid.uuid4()})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
