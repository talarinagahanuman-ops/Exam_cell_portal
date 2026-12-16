from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View

from apps.accounts.forms import AccountProfileForm, AdminUserCreateForm, PortalLoginForm
from apps.accounts.models import User
from apps.accounts.services import (
    clear_login_failures,
    get_client_ip,
    is_login_locked,
    record_login_failure,
)
from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin


class PortalLoginView(View):
    template_name = "accounts/login.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("core:dashboard_redirect")
        return render(request, self.template_name, {"form": PortalLoginForm(request)})

    def post(self, request):
        form = PortalLoginForm(request, data=request.POST)
        raw_username = request.POST.get("username", "").strip()
        ip = get_client_ip(request)

        locked, minutes = is_login_locked(raw_username, ip)
        if locked:
            messages.error(
                request,
                f"Too many failed login attempts. Account is temporarily locked for {minutes} minute(s).",
            )
            return render(request, self.template_name, {"form": form}, status=429)

        # Allow logging in with Student ID (mapped to user's username)
        lookup_username = raw_username
        if raw_username and not User.objects.filter(username=raw_username).exists():
            from apps.students.models import Student

            student = Student.objects.select_related("user").filter(
                student_id__iexact=raw_username
            ).first()
            if student:
                lookup_username = student.user.username

        user = authenticate(
            request,
            username=lookup_username,
            password=request.POST.get("password", ""),
        )
        if user is not None and user.is_active:
            clear_login_failures(raw_username, ip)
            login(request, user)
            log_audit_event(
                user=user,
                action="LOGIN",
                obj=user,
                new_value={"role": user.role},
                request=request,
            )
            messages.success(request, f"Welcome back, {user.get_full_name() or user.username}.")
            next_url = request.GET.get("next") or request.POST.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect("core:dashboard_redirect")

        record_login_failure(raw_username, ip)
        messages.error(request, "Invalid credentials. Please verify your username/Student ID and password.")
        return render(request, self.template_name, {"form": form}, status=401)


class PortalLogoutView(View):
    def post(self, request):
        if request.user.is_authenticated:
            log_audit_event(
                user=request.user,
                action="LOGOUT",
                obj=request.user,
                request=request,
            )
            logout(request)
            messages.info(request, "You have been securely logged out.")
        return redirect("core:home")


class ProfileView(LoginRequiredMixin, View):
    template_name = "accounts/profile.html"

    def get(self, request):
        form = AccountProfileForm(instance=request.user)
        student_profile = getattr(request.user, "student_profile", None)
        return render(
            request,
            self.template_name,
            {"form": form, "student_profile": student_profile},
        )

    def post(self, request):
        form = AccountProfileForm(request.POST, instance=request.user)
        student_profile = getattr(request.user, "student_profile", None)
        if form.is_valid():
            form.save()
            messages.success(request, "Account details updated successfully.")
            return redirect("accounts:profile")
        return render(
            request,
            self.template_name,
            {"form": form, "student_profile": student_profile},
        )


class PortalPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Password changed successfully.")
        log_audit_event(
            user=self.request.user,
            action="PASSWORD_CHANGED",
            obj=self.request.user,
            request=self.request,
        )
        return super().form_valid(form)


class UserListView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "accounts/user_list.html"

    def get(self, request):
        q = request.GET.get("q", "").strip()
        role = request.GET.get("role", "").strip()
        qs = User.objects.all().order_by("role", "username")
        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
            )
        if role:
            qs = qs.filter(role=role)

        paginator = Paginator(qs, 20)
        page_obj = paginator.get_page(request.GET.get("page"))
        return render(
            request,
            self.template_name,
            {
                "page_obj": page_obj,
                "q": q,
                "selected_role": role,
                "roles": User.Role.choices,
            },
        )


class UserCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "accounts/user_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": AdminUserCreateForm()})

    def post(self, request):
        form = AdminUserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_audit_event(
                user=request.user,
                action="USER_CREATED",
                obj=user,
                new_value={"username": user.username, "role": user.role},
                request=request,
            )
            messages.success(request, f"User {user.username} created successfully.")
            return redirect("accounts:user_list")
        return render(request, self.template_name, {"form": form})


class UserToggleActiveView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)

    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target == request.user:
            messages.error(request, "You cannot deactivate your own active session account.")
            return redirect("accounts:user_list")
        old_val = target.is_active
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        log_audit_event(
            user=request.user,
            action="USER_STATUS_CHANGED",
            obj=target,
            old_value={"is_active": old_val},
            new_value={"is_active": target.is_active},
            request=request,
        )
        messages.success(
            request,
            f"User {target.username} is now {'active' if target.is_active else 'inactive'}.",
        )
        return redirect("accounts:user_list")
