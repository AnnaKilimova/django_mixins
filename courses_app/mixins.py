from django.contrib import messages
from django.contrib.auth.mixins import AccessMixin
from django.http import JsonResponse, HttpResponseRedirect
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.functional import cached_property
from django.db.models import DateField, DateTimeField
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone


class SimpleLoginRequiredMixin(AccessMixin):
    """
    Ensures that only authenticated users can access the view.

    How it works:
        This mixin overrides `dispatch()` and checks whether `request.user.is_authenticated`
        is True. If the user is not authenticated, it calls `handle_no_permission()`,
        which redirects the user to the login page (defined by `login_url` or Django's
        default LOGIN_URL setting).

    When to use:
        Use this mixin for any view that should require user authentication, such as
        creating, editing, or deleting objects.

    Notes:
        - Similar to Django's built-in `LoginRequiredMixin`, but provides more control
          over redirection behavior.
        - Set `login_url` in the view if you want to override the default redirect target.
    """
    login_url = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)


class StaffRequiredMixin(AccessMixin):
    """
    Restricts access to staff users only (`is_staff=True`).

    How it works:
        In `dispatch()`, this mixin checks whether the current user is authenticated
        and marked as a staff user. If not, `handle_no_permission()` is triggered.

    When to use:
        Apply this mixin to views that handle administrative or sensitive operations,
        such as deleting records, managing restricted resources, or performing system-level actions.

    Notes:
        - Staff users are not the same as superusers; they simply have administrative
          access rights within Django’s permission system.
    """

    def dispatch(self, request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_staff):
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)


class PermissionRequiredMixin(AccessMixin):
    """
    Requires that the user has a specific Django permission.

    How it works:
        Each view must define a `required_permission` attribute, such as
        `'app_label.permission_codename'`. In `dispatch()`, the mixin verifies that
        the user has this permission using `request.user.has_perm()`.

    When to use:
        Use this mixin when a view should be protected by Django's permission system.
        It is suitable for views that manage sensitive or restricted objects.

    Notes:
        - If `required_permission` is not defined, access is allowed.
        - No permission = request handled by `handle_no_permission()`.
    """
    required_permission = None

    def dispatch(self, request, *args, **kwargs):
        perm = getattr(self, 'required_permission', None)
        if perm and not request.user.has_perm(perm):
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)


class FormValidMessageMixin:
    """
    Adds a success message when a form is successfully submitted.

    How it works:
        After `form_valid()` completes and the object is saved, this mixin calls
        `messages.success(request, success_message)` if `success_message` is defined.

    When to use:
        Use this mixin for CreateView, UpdateView, or any other form-based view
        where you want to display a confirmation message to the user.

    Requirements:
        Django's message framework must be enabled (it is enabled by default).

    Notes:
        - If messages are improperly configured, the mixin silently ignores errors
          to avoid breaking the view.
    """
    success_message = None

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.success_message:
            try:
                messages.success(self.request, self.success_message)
            except Exception:
                pass
        return response


class AjaxableResponseMixin:
    """
    Provides JSON responses for AJAX-based form submissions.

    How it works:
        - If a form is invalid and the request is AJAX (`XMLHttpRequest`), the mixin
          returns a JSON object containing form errors with status 400.
        - If the form is valid and the request is AJAX, the mixin returns JSON with:
            * the created object's primary key (`pk`)
            * the view's `success_url`

    When to use:
        Use this mixin for views that need to support both standard HTML form
        submissions and modern AJAX-based workflows.

    Notes:
        - It does not override normal HTML behavior.
        - Designed to work with CreateView/UpdateView workflow.
    """

    def form_invalid(self, form):
        response = super().form_invalid(form)
        if self.request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'errors': form.errors}, status=400)
        return response

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.request.headers.get('x-requested-with') == 'XMLHttpRequest':
            data = {
                'pk': getattr(self.object, 'pk', None),
                'success_url': getattr(self, 'success_url', ''),
            }
            return JsonResponse(data)
        return response


class AddTitleToContextMixin:
    """
    Adds a `page_title` variable to the template context.

    How it works:
        This mixin overrides `get_context_data()` and includes a `page_title`
        value if it is defined in the view class.

    When to use:
        Use this mixin when your base templates require a dynamic page title,
        such as in dashboard headers or page headings.

    Notes:
        - Set `page_title = "Your Title"` in the view.
    """
    page_title = None

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.page_title:
            ctx['page_title'] = self.page_title
        return ctx


class QuerysetSearchMixin:
    """
    Provides simple search functionality in ListView querysets.

    How it works:
        - Reads a search query from GET parameter (default: `q`).
        - Uses the `search_fields` list to build a dynamic OR-filter using
          `__icontains` for each field.
        - Returns a filtered queryset.

    When to use:
        Apply this mixin to ListView-based views that require basic, case-insensitive
        text search across multiple fields.

    Requirements:
        - Define `search_fields` in the view, e.g.:
              search_fields = ['title', 'description']

    Notes:
        - If the search query is empty or `search_fields` is not defined, the original
          queryset is returned unchanged.
    """
    search_param = 'q'
    search_fields = None

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get(self.search_param, '').strip()
        fields = getattr(self, 'search_fields', None)
        if q and fields:
            from django.db.models import Q
            query = Q()
            for f in fields:
                query |= Q(**{f"{f}__icontains": q})
            qs = qs.filter(query)
        return qs


class OrderingMixin:
    """
    Adds dynamic ordering support to ListView querysets.

    How it works:
        - Reads an ordering value from GET parameter (default: `order_by`).
        - If present, applies it directly to the queryset using `.order_by()`.
        - If not present, checks if the view defines the `ordering` attribute.
        - If neither is provided, the default queryset ordering is used.

    When to use:
        Apply this mixin when you want to allow users to sort results by different fields
        without writing additional logic.

    Notes:
        - Supports list/tuple or a single string for the `ordering` attribute.
        - User-supplied GET ordering must match valid model fields.
    """
    order_param = 'order_by'

    def get_queryset(self):
        qs = super().get_queryset()
        order_by = self.request.GET.get(self.order_param)
        if order_by:
            return qs.order_by(order_by)
        ordering = getattr(self, 'ordering', None)
        if ordering:
            return qs.order_by(*ordering) if isinstance(ordering, (list, tuple)) else qs.order_by(ordering)
        return qs


class PaginateByParamMixin:
    """
    Allows the pagination size (`paginate_by`) to be dynamically changed via GET parameters.

    How it works:
        - Reads a GET parameter (default: `per_page`).
        - If it contains a valid positive integer, this value is used as the page size.
        - Otherwise, the default `paginate_by` value in the view is used.

    When to use:
        Use this mixin for ListViews where the user may want to choose how many items
        appear on a single page.

    Notes:
        - Must be used with views that already support pagination.
    """
    per_page_param = 'per_page'

    def get_paginate_by(self, queryset):
        per = self.request.GET.get(self.per_page_param)
        if per and str(per).isdigit():
            return int(per)
        return super().get_paginate_by(queryset)


class JsonListMixin:
    """
    Returns a JSON representation of the queryset when `?format=json` is requested.

    How it works:
        - Checks whether GET parameter `format=json` is present.
        - If so, serializes the queryset into a list of dictionaries.
        - Converts DateField and DateTimeField values into ISO format.
        - Returns the result as a JsonResponse.
        - Otherwise, proceeds with the normal template rendering.

    When to use:
        Apply this mixin to ListView when you need both HTML and JSON output
        for the same endpoint.

    Notes:
        - Only simple fields are serialized (concrete, non-relational model fields).
        - Uses DjangoJSONEncoder to support additional Django field types.
    """
    json_param = 'format'
    json_value = 'json'

    def _serialize_qs(self, qs):
        rows = []
        for obj in qs:
            data = {}
            for field in obj._meta.get_fields():
                if getattr(field, 'concrete', False) and not getattr(field, 'is_relation', False):
                    name = field.name
                    val = getattr(obj, name)
                    if isinstance(field, (DateField, DateTimeField)):
                        data[name] = val.isoformat() if val is not None else None
                    else:
                        data[name] = val
            rows.append(data)
        return rows

    def render_to_response(self, context, **response_kwargs):
        fmt = self.request.GET.get(self.json_param)
        if fmt == self.json_value:
            qs = context.get(self.context_object_name) or context.get('object_list') or self.get_queryset()
            data = self._serialize_qs(qs)
            return JsonResponse(data, safe=False)
        return super().render_to_response(context, **response_kwargs)
