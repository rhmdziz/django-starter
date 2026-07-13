import io
import openpyxl
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


def create_test_excel(headers, rows):
    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Test Sheet"
    sheet.append(headers)
    for r in rows:
        sheet.append(r)
    
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out


class ExcelImportExportTests(APITestCase):
    def setUp(self):
        # Create a test admin user
        self.user = User.objects.create_user(
            email="admin@example.com",
            password="adminpassword123",
            full_name="Admin User",
            phone_number="08123456789"
        )
        self.client.force_authenticate(user=self.user)
        self.import_url = reverse("data_io:users-import")
        self.export_url = reverse("data_io:users-export")
        self.template_url = reverse("data_io:users-import-template")

    def test_export_users_success(self):
        # Create another user to export
        User.objects.create_user(
            email="testuser@example.com",
            password="testpass123",
            full_name="Test User",
            phone_number="08111111111"
        )

        response = self.client.get(self.export_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        # Parse Excel output to check content
        wb = openpyxl.load_workbook(io.BytesIO(response.content), data_only=True)
        sheet = wb.active
        
        # Check header
        headers = [cell.value for cell in sheet[1]]
        self.assertEqual(headers, ["Email", "Full Name", "Phone Number"])

        # Check rows content
        rows = list(sheet.iter_rows(min_row=2, values_only=True))
        # Ensure our users are in the output (admin + testuser)
        emails = [row[0] for row in rows]
        self.assertIn("admin@example.com", emails)
        self.assertIn("testuser@example.com", emails)

    def test_import_users_all_or_nothing_success(self):
        # Create test Excel with valid rows
        headers = ["Email", "Full Name", "Phone Number", "Password"]
        rows = [
            ["new1@example.com", "New User One", "081234", "pass123"],
            ["new2@example.com", "New User Two", "085678", "pass456"]
        ]
        excel_file = create_test_excel(headers, rows)
        excel_file.name = "import_test.xlsx"

        data = {
            "file": excel_file,
            "mode": "ALL_OR_NOTHING"
        }

        response = self.client.post(self.import_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify ImportJob status
        self.assertEqual(response.data["data"]["status"], "COMPLETED")
        self.assertEqual(response.data["data"]["processed_rows"], 2)
        self.assertEqual(response.data["data"]["total_rows"], 2)

        # Verify database inserts
        self.assertTrue(User.objects.filter(email="new1@example.com").exists())
        self.assertTrue(User.objects.filter(email="new2@example.com").exists())

    def test_import_users_all_or_nothing_rollback_on_error(self):
        # Create Excel where row 2 is valid, but row 3 has an invalid/duplicate email
        headers = ["Email", "Full Name", "Phone Number", "Password"]
        rows = [
            ["valid@example.com", "Valid User", "081234", "pass123"],
            ["admin@example.com", "Duplicate Admin User", "085678", "pass456"]  # Duplicate email!
        ]
        excel_file = create_test_excel(headers, rows)
        excel_file.name = "import_rollback_test.xlsx"

        data = {
            "file": excel_file,
            "mode": "ALL_OR_NOTHING"
        }

        response = self.client.post(self.import_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Verify database rollback - valid@example.com MUST NOT be created
        self.assertFalse(User.objects.filter(email="valid@example.com").exists())

        # Check response contains row-specific error detail
        self.assertIn("errors", response.data)
        row_errors = response.data["errors"]["row_errors"]
        self.assertEqual(len(row_errors), 1)
        self.assertEqual(row_errors[0]["row"], 3)  # Duplicate admin user is on row 3 (start=2 + index 1)
        self.assertIn("email", row_errors[0]["errors"])

    def test_import_users_skip_and_report_success(self):
        # Create Excel where row 2 is valid, row 3 has duplicate email, row 4 is valid
        headers = ["Email", "Full Name", "Phone Number", "Password"]
        rows = [
            ["skip1@example.com", "Skip User One", "081234", "pass123"],
            ["admin@example.com", "Duplicate Admin", "085678", "pass456"],  # Should fail and be skipped
            ["skip2@example.com", "Skip User Two", "089999", "pass789"]
        ]
        excel_file = create_test_excel(headers, rows)
        excel_file.name = "import_skip_test.xlsx"

        data = {
            "file": excel_file,
            "mode": "SKIP_AND_REPORT"
        }

        response = self.client.post(self.import_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify ImportJob status
        self.assertEqual(response.data["data"]["status"], "COMPLETED")
        self.assertEqual(response.data["data"]["processed_rows"], 2)
        self.assertEqual(response.data["data"]["total_rows"], 3)

        # Verify valid users exist in database
        self.assertTrue(User.objects.filter(email="skip1@example.com").exists())
        self.assertTrue(User.objects.filter(email="skip2@example.com").exists())

        # Verify error summary has the details of the skipped duplicate user
        error_summary = response.data["data"]["error_summary"]
        self.assertIsNotNone(error_summary)
        row_errors = error_summary["row_errors"]
        self.assertEqual(len(row_errors), 1)
        self.assertEqual(row_errors[0]["row"], 3)
        self.assertIn("email", row_errors[0]["errors"])

    def test_download_import_template_success(self):
        response = self.client.get(self.template_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        wb = openpyxl.load_workbook(io.BytesIO(response.content), data_only=True)
        sheet = wb.active

        # Check headers
        headers = [cell.value for cell in sheet[1]]
        self.assertEqual(headers, ["Email", "Full Name", "Phone Number", "Password"])

        # Check example row exists
        rows = list(sheet.iter_rows(min_row=2, values_only=True))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "budi.susanto@example.com")
        self.assertEqual(rows[0][1], "Budi Susanto")
        self.assertEqual(rows[0][2], "081234567890")
        self.assertEqual(rows[0][3], "passwordBudi123")

    @override_settings(EXCEL_IMPORT_MAX_ROWS=1)
    def test_import_users_row_limit_error(self):
        headers = ["Email", "Full Name", "Phone Number", "Password"]
        rows = [
            ["new1@example.com", "New User One", "081234", "pass123"],
            ["new2@example.com", "New User Two", "085678", "pass456"]
        ]
        excel_file = create_test_excel(headers, rows)
        excel_file.name = "import_test_limit.xlsx"

        data = {
            "file": excel_file,
            "mode": "ALL_OR_NOTHING"
        }

        response = self.client.post(self.import_url, data, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("file", response.data["errors"])
        self.assertIn("melebihi batas maksimum", response.data["errors"]["file"][0])

