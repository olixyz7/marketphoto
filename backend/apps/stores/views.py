from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.exceptions import success_response
from apps.core.permissions import IsAdminUser, IsEmployeeUser

from .models import Employee, Store
from .serializers import (
    EmployeeDetailSerializer,
    EmployeeListSerializer,
    EmployeeUpdateSerializer,
    EmployeeWriteSerializer,
    StoreSerializer,
)
from . import services


class StoreViewSet(viewsets.ModelViewSet):
    queryset = Store.objects.annotate(employee_count_anno=Count("employee_links")).all()
    serializer_class = StoreSerializer
    permission_classes = [IsAdminUser]
    search_fields = ["code", "name"]
    filterset_fields = ["is_active"]
    ordering_fields = ["name", "id", "created_at"]

    def list(self, request, *args, **kwargs):
        return success_response(super().list(request, *args, **kwargs).data)

    def retrieve(self, request, *args, **kwargs):
        return success_response(self.get_serializer(self.get_object()).data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return success_response(serializer.data, status_code=201)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return success_response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        self.perform_destroy(self.get_object())
        return success_response(None, message="已删除")


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.annotate(store_count_anno=Count("store_links")).select_related("user")
    permission_classes = [IsAdminUser]
    search_fields = ["employee_no", "name", "phone"]
    filterset_fields = ["status"]
    ordering_fields = ["created_at", "employee_no", "name"]
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return EmployeeDetailSerializer
        return EmployeeListSerializer

    def list(self, request, *args, **kwargs):
        return success_response(super().list(request, *args, **kwargs).data)

    def retrieve(self, request, *args, **kwargs):
        employee = self.get_object()
        return success_response(EmployeeDetailSerializer(employee).data)

    def create(self, request, *args, **kwargs):
        serializer = EmployeeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        password = data.get("password") or ""
        if not password:
            return Response(
                {"code": 400, "message": "请设置初始密码", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            employee = services.create_employee(
                employee_no=data["employee_no"],
                name=data["name"],
                phone=data.get("phone", ""),
                password=password,
                status=data.get("status", "active"),
                store_ids=data.get("store_ids"),
                default_store_id=data.get("default_store_id"),
            )
        except ValueError as exc:
            return Response(
                {"code": 400, "message": str(exc), "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return success_response(EmployeeDetailSerializer(employee).data, status_code=201)

    def update(self, request, *args, **kwargs):
        employee = self.get_object()
        serializer = EmployeeUpdateSerializer(data=request.data, partial=kwargs.get("partial", False))
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            services.update_employee(
                employee,
                name=data.get("name"),
                phone=data.get("phone"),
                password=data.get("password") or None,
                status=data.get("status"),
                store_ids=data.get("store_ids"),
                default_store_id=data.get("default_store_id"),
            )
        except ValueError as exc:
            return Response(
                {"code": 400, "message": str(exc), "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        employee.refresh_from_db()
        return success_response(EmployeeDetailSerializer(employee).data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        employee = self.get_object()
        user = employee.user
        self.perform_destroy(employee)
        user.delete()
        return success_response(None, message="已删除")

    @action(detail=True, methods=["post"])
    def reset_password(self, request, pk=None):
        employee = self.get_object()
        password = (request.data.get("password") or "").strip()
        if not password:
            return Response(
                {"code": 400, "message": "请提供新密码", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        employee.user.set_password(password)
        employee.user.save(update_fields=["password"])
        return success_response({"message": "密码已重置"})
