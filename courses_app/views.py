from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .models import Course
from .forms import CourseForm

from .mixins import (
    SimpleLoginRequiredMixin,
    FormValidMessageMixin,
    AjaxableResponseMixin,
    QuerysetSearchMixin,
    PaginateByParamMixin,
    AddTitleToContextMixin,
    StaffRequiredMixin,
    JsonListMixin,
)


class CourseListView(
    SimpleLoginRequiredMixin,
    QuerysetSearchMixin,
    PaginateByParamMixin,
    JsonListMixin,
    ListView,
):
    """
    Displays a list of courses with optional search, pagination control,
    and JSON output support.

    How it works:
        This view extends Django's ListView but adds extra functionality
        through mixins:

        - SimpleLoginRequiredMixin:
              Ensures that only authenticated users can access the course list.

        - QuerysetSearchMixin:
              Enables searching through courses using the `?q=` GET parameter.
              The search is applied to the fields defined in `search_fields`.

        - PaginateByParamMixin:
              Allows users to dynamically change page size using `?per_page=`,
              while falling back to the default `paginate_by` value if not set.

        - JsonListMixin:
              When the user includes `?format=json`, the view returns a JSON
              response instead of rendering an HTML template.

    Usage:
        This view is suitable for dashboards, catalog pages, or API-like
        endpoints where both HTML and JSON output might be needed.

    Attributes:
        model (Course): The model used for listing.
        template_name (str): The HTML template to render.
        context_object_name (str): The context variable for the list.
        ordering (list): Default sorting order.
        paginate_by (int): Default number of items per page.
        search_fields (list): Fields used for text search.
    """
    model = Course
    template_name = 'courses_app/course_list.html'
    context_object_name = 'courses'
    ordering = ['-created_at']
    paginate_by = 10
    search_fields = ['title', 'description']


class CourseDetailView(SimpleLoginRequiredMixin, AddTitleToContextMixin, DetailView):
    """
    Displays detailed information about a single course.

    How it works:
        - SimpleLoginRequiredMixin:
              Blocks access for unauthenticated users.

        - AddTitleToContextMixin:
              Adds `page_title` to the template context, which can be used
              in layout templates for headers or browser titles.

    Usage:
        Use this view on a page where users need to see full information
        about one specific course.

    Attributes:
        model (Course): The model to retrieve.
        template_name (str): HTML template for the course detail.
        context_object_name (str): Name of the context variable.
        page_title (str): Static page title added to the context.
    """
    model = Course
    template_name = 'courses_app/course_detail.html'
    context_object_name = 'course'
    page_title = 'Course Overview'


class CourseCreateView(SimpleLoginRequiredMixin, FormValidMessageMixin, AjaxableResponseMixin, CreateView):
    """
    Creates a new course using a form, with optional AJAX support and a
    confirmation message.

    How it works:
        - SimpleLoginRequiredMixin:
              Restricts access to authenticated users only.

        - FormValidMessageMixin:
              Shows `success_message` when the form submission succeeds.

        - AjaxableResponseMixin:
              When the request is AJAX, the view returns a JSON response
              instead of redirecting.

    Usage:
        Use this view when staff or authenticated users need to add new
        courses via a form, either through regular HTML or AJAX.

    Attributes:
        model (Course): The model being created.
        form_class (CourseForm): The form used for creation.
        success_url (str): URL to redirect after successful creation.
        success_message (str): Message displayed upon success.
    """
    model = Course
    form_class = CourseForm
    template_name = 'courses_app/course_form.html'
    success_url = reverse_lazy('courses:list')
    success_message = 'Course has been successfully created.'


class CourseUpdateView(SimpleLoginRequiredMixin, FormValidMessageMixin, AjaxableResponseMixin, UpdateView):
    """
    Updates an existing course using a form, with support for AJAX requests
    and user confirmation messages.

    How it works:
        - SimpleLoginRequiredMixin:
              Only authenticated users may update courses.

        - FormValidMessageMixin:
              Adds a success notification after the course is updated.

        - AjaxableResponseMixin:
              If the request is AJAX, returns JSON instead of performing
              a standard redirect.

    Usage:
        Useful for edit pages in dashboards or admin panels where users
        modify course information.

    Attributes:
        model (Course): The course being updated.
        form_class (CourseForm): Form used to update the object.
        success_url (str): Redirect location after a successful update.
        success_message (str): Message shown to the user.
    """
    model = Course
    form_class = CourseForm
    template_name = 'courses_app/course_form.html'
    success_url = reverse_lazy('courses:list')
    success_message = 'Course has been successfully updated.'


class CourseDeleteView(SimpleLoginRequiredMixin, StaffRequiredMixin, FormValidMessageMixin, DeleteView):
    """
    Deletes a course. Access is restricted to staff users, and a success
    message is displayed after the deletion.

    How it works:
        - SimpleLoginRequiredMixin:
              Ensures the user is authenticated.

        - StaffRequiredMixin:
              Allows access only if the user has `is_staff=True`.

        - FormValidMessageMixin:
              Shows a success message after the course is deleted.

    Usage:
        Use this view in admin panels or dashboards where only staff users
        should be able to remove courses.

    Attributes:
        model (Course): The object to delete.
        success_url (str): Redirect URL after deletion.
        success_message (str): Message displayed after successful removal.
    """
    model = Course
    template_name = 'courses_app/course_confirm_delete.html'
    success_url = reverse_lazy('courses:list')
    success_message = 'Course has been successfully deleted.'
