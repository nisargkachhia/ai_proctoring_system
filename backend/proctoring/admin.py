from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model

from .models import Exam, ExamSession, ProctorEvent

# Optional Token model support (IF you install rest_framework.authtoken)
try:
    from rest_framework.authtoken.models import Token
    TOKEN_ENABLED = True
except:
    TOKEN_ENABLED = False

User = get_user_model()


# -------------------------------------------------------
# CUSTOM USER ADMIN (with Groups & Token display)
# -------------------------------------------------------

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "username",
        "email",
        "is_student",
        "is_instructor",
        "is_staff",
        "show_groups",
        "show_token",
    )
    list_filter = (
        "is_student",
        "is_instructor",
        "is_staff",
        "is_superuser",
        "is_active",
        "groups",
    )
    search_fields = ("username", "email")
    ordering = ("username",)

    fieldsets = (
        ("Account Info", {"fields": ("username", "password")}),
        ("Personal Info", {"fields": ("email",)}),
        ("Roles", {"fields": ("is_student", "is_instructor")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "username",
                "email",
                "password1",
                "password2",
                "is_student",
                "is_instructor",
                "is_staff",
                "is_superuser",
                "groups",
            ),
        }),
    )

    # -------------------------------------
    # Display group names in list display
    # -------------------------------------
    def show_groups(self, obj):
        groups = obj.groups.all()
        if not groups:
            return "-"
        return ", ".join([g.name for g in groups])
    show_groups.short_description = "Groups"

    # -------------------------------------
    # Display token (if TokenAuth enabled)
    # -------------------------------------
    def show_token(self, obj):
        if not TOKEN_ENABLED:
            return "JWT (no DB token)"
        token, created = Token.objects.get_or_create(user=obj)
        return token.key[:12] + "..."
    show_token.short_description = "Auth Token"


# -------------------------------------------------------
# ADMIN: EXAM
# -------------------------------------------------------

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("title", "created_by", "start_time", "end_time")
    list_filter = ("created_by", "start_time", "end_time")
    search_fields = ("title", "description", "created_by__username")
    ordering = ("start_time",)


# -------------------------------------------------------
# ADMIN: EXAM SESSION
# -------------------------------------------------------

@admin.register(ExamSession)
class ExamSessionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "student",
        "exam",
        "status",
        "started_at",
        "ended_at",
    )
    list_filter = ("status", "exam", "student")
    search_fields = ("student__username", "exam__title")
    ordering = ("-started_at",)


# -------------------------------------------------------
# ADMIN: PROCTOR EVENTS
# -------------------------------------------------------

@admin.register(ProctorEvent)
class ProctorEventAdmin(admin.ModelAdmin):
    list_display = (
        "event_type",
        "session",
        "confidence",
        "timestamp",
    )
    list_filter = (
        "event_type",
        "session__exam",
        "session__student",
        "timestamp",
    )
    search_fields = ("event_type", "details", "session__student__username")
    ordering = ("-timestamp",)

    # Restrict visibility based on role
    def get_queryset(self, request):
        qs = super().get_queryset(request)

        # Instructors → can see all events
        if request.user.is_instructor:
            return qs

        # Students → only see THEIR OWN exam events
        return qs.filter(session__student=request.user)



# Token model (only if available)
if TOKEN_ENABLED:
    admin.site.register(Token)
