from django.test import TestCase
from courses_app.models import Course
from datetime import date
from django.urls import reverse
from django.contrib.auth.models import User
import json


class CourseModelTest(TestCase):
    """
    Tests for the Course model.

    Purpose:
        Verify basic model behavior such as object creation and string representation.

    How it works:
        - Creates Course instances using the ORM.
        - Asserts fields are set correctly and that auto-generated fields exist.

    Notes:
        - These are simple unit tests focused on the model layer only.
    """

    def test_create_course(self):
        """
        Create a course and check basic fields.

        What it checks:
            - The created course has the expected title.
            - The automatic `created_at` timestamp is populated.

        Why:
            Ensures that model defaults and saving behavior work as expected.
        """
        course = Course.objects.create(
            title="Python",
            description="Learn Python",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 10),
        )
        self.assertEqual(course.title, "Python")
        self.assertIsNotNone(course.created_at)

    def test_str_method(self):
        """
        Verify the model's __str__ returns the title.

        What it checks:
            - The string conversion of a Course instance equals its title.

        Why:
            A readable __str__ helps debugging and admin display.
        """
        course = Course.objects.create(title="Django Course")
        self.assertEqual(str(course), "Django Course")


class BaseTest(TestCase):
    """
    Base test case that prepares common test data.

    Purpose:
        Provide reusable fixtures for view tests: a normal user, a staff user,
        and a sample course instance.

    How it works:
        - setUp() creates two User objects (regular and staff) and one Course.
        - Child test classes inherit from this to reuse the setup.

    Notes:
        - Using a base class avoids repeating creation logic in many tests.
    """

    def setUp(self):
        self.user = User.objects.create_user(
            username="user", password="pass12345"
        )
        self.staff = User.objects.create_user(
            username="admin", password="pass12345", is_staff=True
        )

        self.course = Course.objects.create(
            title="Django",
            description="Web framework",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 10),
        )


# === LIST VIEW TESTS ===
class CourseListViewTests(BaseTest):
    """
    Tests for the Course list view.

    Purpose:
        Ensure the list view respects authentication, search, pagination override,
        and JSON output behavior provided by the mixins.

    How it works:
        - Uses Django test client to request the list endpoint.
        - Checks redirects for unauthenticated users, successful responses for
          logged-in users, and correct behavior for query parameters.
    """

    def test_login_required(self):
        """
        Ensure the list view redirects anonymous users.

        What it checks:
            - Anonymous requests receive a redirect (status 302) to the login page.
        """
        response = self.client.get(reverse("courses:list"))
        self.assertEqual(response.status_code, 302)  # redirect to login

    def test_list_view_authenticated(self):
        """
        Authenticated access returns the course list page.

        What it checks:
            - Logged-in users get status 200.
            - Page content contains the course title.
        """
        self.client.login(username="user", password="pass12345")
        response = self.client.get(reverse("courses:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Django")

    def test_search_mixin(self):
        """
        Search filter works using the `q` GET parameter.

        What it checks:
            - Partial match returns expected course.
            - Different query that doesn't match excludes the course.
        """
        self.client.login(username="user", password="pass12345")

        response = self.client.get(reverse("courses:list"), {"q": "Djan"})
        self.assertContains(response, "Django")

        response = self.client.get(reverse("courses:list"), {"q": "Python"})
        self.assertNotContains(response, "Django")

    def test_paginate_by_param_mixin(self):
        """
        The per_page GET parameter overrides paginate_by.

        What it checks:
            - Requesting per_page=1 returns exactly one item in the context list.
        """
        self.client.login(username="user", password="pass12345")

        # Change items per page via GET param
        response = self.client.get(reverse("courses:list"), {"per_page": 1})
        self.assertEqual(len(response.context["courses"]), 1)

    def test_json_list_mixin(self):
        """
        When format=json is requested, the view returns JSON.

        What it checks:
            - Response status is 200.
            - JSON body contains course data and expected keys.
        """
        self.client.login(username="user", password="pass12345")

        response = self.client.get(reverse("courses:list"), {"format": "json"})
        self.assertEqual(response.status_code, 200)

        body = json.loads(response.content)
        self.assertEqual(body[0]["title"], "Django")


# === DETAIL VIEW TEST ===
class CourseDetailViewTests(BaseTest):
    """
    Tests for the Course detail view.

    Purpose:
        Verify that detail pages require login, provide correct content, and
        include context variables added by mixins (like page_title).
    """

    def test_login_required(self):
        """
        Ensure anonymous users are redirected from the detail page.
        """
        url = reverse("courses:detail", kwargs={"pk": self.course.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)  # redirect

    def test_detail_authenticated(self):
        """
        Authenticated users can access the detail page and see expected content.

        What it checks:
            - Status code 200 for logged-in users.
            - Page contains course title.
            - The context includes 'page_title' provided by AddTitleToContextMixin.
        """
        self.client.login(username="user", password="pass12345")
        url = reverse("courses:detail", kwargs={"pk": self.course.pk})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Django")
        self.assertIn("page_title", response.context)


# === CREATE VIEW TESTS ===
class CourseCreateViewTests(BaseTest):
    """
    Tests for creating courses via the CreateView.

    Purpose:
        Ensure creation requires authentication, that standard form submission
        creates objects, and that AJAX form submission returns JSON with a primary key.
    """

    def test_create_requires_login(self):
        """
        Unauthenticated users are redirected when accessing the create page.
        """
        response = self.client.get(reverse("courses:create"))
        self.assertEqual(response.status_code, 302)

    def test_create_authenticated(self):
        """
        A logged-in user can create a course via POST.

        What it checks:
            - After POST, the view redirects (status 302).
            - The new Course exists in the database.
        """
        self.client.login(username="user", password="pass12345")

        response = self.client.post(reverse("courses:create"), {
            "title": "New Course",
            "description": "Test",
            "start_date": "2024-02-01",
            "end_date": "2024-02-10",
        })

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Course.objects.filter(title="New Course").exists())

    def test_create_ajax(self):
        """
        AJAX creation returns JSON containing the created object's pk.

        What it checks:
            - Status 200 for AJAX POST.
            - JSON body contains 'pk' key.
        """
        self.client.login(username="user", password="pass12345")

        response = self.client.post(
            reverse("courses:create"),
            {
                "title": "AJAX Course",
                "description": "Test",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn("pk", data)


# === UPDATE VIEW TESTS ===
class CourseUpdateViewTests(BaseTest):
    """
    Tests for updating courses using UpdateView.

    Purpose:
        Confirm update view requires login, processes standard POST updates,
        and supports AJAX updates returning JSON.
    """

    def test_update_requires_login(self):
        """
        Anonymous users are redirected from the update page.
        """
        url = reverse("courses:update", kwargs={"pk": self.course.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_update_authenticated(self):
        """
        A logged-in user can update a course via standard POST.

        What it checks:
            - The view redirects after successful POST.
            - The Course instance in the DB reflects the new title.
        """
        self.client.login(username="user", password="pass12345")
        url = reverse("courses:update", kwargs={"pk": self.course.pk})

        response = self.client.post(url, {"title": "Updated Django"})
        self.assertEqual(response.status_code, 302)

        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Updated Django")

    def test_ajax_update(self):
        """
        AJAX update returns JSON with the updated object's pk.

        What it checks:
            - Status 200 for AJAX POST.
            - JSON contains 'pk'.
        """
        self.client.login(username="user", password="pass12345")
        url = reverse("courses:update", kwargs={"pk": self.course.pk})

        response = self.client.post(
            url,
            {"title": "AJAX Updated"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )

        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn("pk", data)


# === DELETE VIEW TESTS ===
class CourseDeleteViewTests(BaseTest):
    """
    Tests for deleting courses using DeleteView.

    Purpose:
        Ensure deletion is protected by authentication and staff checks,
        and that successful deletion removes the object from the database.
    """

    def test_delete_requires_login(self):
        """
        Anonymous users are redirected when accessing the delete page.
        """
        url = reverse("courses:delete", kwargs={"pk": self.course.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_delete_requires_staff(self):
        """
        Regular authenticated users do not have permission to delete.

        What it checks:
            - A non-staff logged-in user receives HTTP 403 (forbidden).
            - This verifies StaffRequiredMixin enforcement.
        """
        self.client.login(username="user", password="pass12345")
        url = reverse("courses:delete", kwargs={"pk": self.course.pk})
        response = self.client.get(url)

        # SimpleLoginRequiredMixin passed, but StaffRequiredMixin forbids
        self.assertEqual(response.status_code, 403)

    def test_delete_staff(self):
        """
        Staff users can delete a course via POST.

        What it checks:
            - After POST by staff user, the view redirects.
            - The Course object no longer exists in the database.
        """
        self.client.login(username="admin", password="pass12345")
        url = reverse("courses:delete", kwargs={"pk": self.course.pk})

        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Course.objects.filter(pk=self.course.pk).exists())
