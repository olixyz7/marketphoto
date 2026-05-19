from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import success_response
from apps.core.permissions import IsEmployeeUser

from .auth_config import get_h5_login_config
from .services import (
    EmployeeAuthError,
    employee_login,
    get_default_store,
    get_employee_stores,
    set_employee_default_store,
)
from .serializers import H5LoginSerializer, H5SetDefaultStoreSerializer


class H5AuthConfigView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return success_response(get_h5_login_config())


class H5LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = H5LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            employee = employee_login(
                employee_no=data["employee_no"],
                password=data["password"],
            )
        except EmployeeAuthError as exc:
            return Response(
                {"code": 400, "message": str(exc), "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )

        token, _ = Token.objects.get_or_create(user=employee.user)
        default_store = get_default_store(employee)
        stores = get_employee_stores(employee)
        return success_response(
            {
                "token": token.key,
                "employee": {
                    "id": employee.id,
                    "employee_no": employee.employee_no,
                    "name": employee.name,
                    "phone": employee.phone,
                    "stores": stores,
                    "default_store_id": default_store.id if default_store else None,
                },
            }
        )


class H5LogoutView(APIView):
    permission_classes = [IsEmployeeUser]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return success_response({"message": "已退出登录"})


class H5MeView(APIView):
    permission_classes = [IsEmployeeUser]

    def get(self, request):
        employee = request.user.employee_profile
        default_store = get_default_store(employee)
        return success_response(
            {
                "id": employee.id,
                "employee_no": employee.employee_no,
                "name": employee.name,
                "phone": employee.phone,
                "stores": get_employee_stores(employee),
                "default_store_id": default_store.id if default_store else None,
            }
        )


class H5SetDefaultStoreView(APIView):
    permission_classes = [IsEmployeeUser]

    def post(self, request):
        serializer = H5SetDefaultStoreSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        employee = request.user.employee_profile
        try:
            store = set_employee_default_store(employee, serializer.validated_data["store_id"])
        except ValueError as exc:
            return Response(
                {"code": 400, "message": str(exc), "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return success_response(
            {
                "default_store_id": store.id,
                "stores": get_employee_stores(employee),
            }
        )
