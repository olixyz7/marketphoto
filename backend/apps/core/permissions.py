from rest_framework.permissions import BasePermission


class IsAdminUser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class IsEmployeeUser(BasePermission):
    """已登录且为启用状态的员工（非后台管理员账号）。"""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or user.is_staff:
            return False
        profile = getattr(user, "employee_profile", None)
        return bool(profile and profile.is_active)
