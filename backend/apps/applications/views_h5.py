from datetime import timedelta

from django.conf import settings
from django.db.models import Count, Prefetch, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Category
from apps.catalog.serializers import CategorySerializer
from apps.core.exceptions import success_response
from apps.core.permissions import IsEmployeeUser
from apps.core.storage import get_storage
from apps.generations.progress import refresh_application_status_from_generations
from apps.stores.services import employee_can_access_store, get_default_store

from .h5_status import employee_status_filter_q
from .models import Application, ApplicationStatus, ProductSKU
from .serializers import (
    H5ApplicationCreateSerializer,
    H5ApplicationDetailSerializer,
    H5ApplicationSuccessSerializer,
    H5MyApplicationSerializer,
)
from .services import create_application


def _employee_applications_qs(employee):
    """本人申请：优先 employee 外键，兼容早期仅 submitter_ref 的数据。"""
    return Application.objects.filter(
        Q(employee=employee)
        | Q(employee__isnull=True, submitter_ref=employee.employee_no)
    )


def _apply_my_application_filters(qs, request):
    status_filter = (request.query_params.get("status") or "").strip()
    if status_filter in (
        ApplicationStatus.PENDING,
        ApplicationStatus.REJECTED,
        ApplicationStatus.APPROVED,
    ):
        qs = qs.filter(**employee_status_filter_q(status_filter))

    time_range = (request.query_params.get("time_range") or "").strip()
    created_from = (request.query_params.get("created_from") or "").strip()
    created_to = (request.query_params.get("created_to") or "").strip()

    now = timezone.now()
    today = timezone.localdate()
    if time_range == "today":
        qs = qs.filter(created_at__date=today)
    elif time_range == "7d":
        qs = qs.filter(created_at__gte=now - timedelta(days=7))
    elif time_range == "30d":
        qs = qs.filter(created_at__gte=now - timedelta(days=30))
    elif time_range == "month":
        qs = qs.filter(created_at__year=today.year, created_at__month=today.month)

    if created_from:
        qs = qs.filter(created_at__date__gte=created_from)
    if created_to:
        qs = qs.filter(created_at__date__lte=created_to)
    return qs


class H5CategoryListView(APIView):
    permission_classes = [IsEmployeeUser]

    def get(self, request):
        qs = Category.objects.filter(is_active=True)
        return success_response(CategorySerializer(qs, many=True).data)


class H5UploadView(APIView):
    permission_classes = [IsEmployeeUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file = request.FILES.get("file")
        if not file:
            return Response(
                {"code": 400, "message": "请上传文件", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        content_type = getattr(file, "content_type", "") or ""
        if content_type not in settings.ALLOWED_IMAGE_CONTENT_TYPES:
            return Response(
                {"code": 400, "message": "仅支持 JPG/PNG/WebP 图片", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if file.size > settings.MAX_UPLOAD_SIZE_BYTES:
            return Response(
                {"code": 400, "message": f"图片不能超过 {settings.MAX_UPLOAD_SIZE_MB}MB", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        storage = get_storage()
        image_url, storage_key = storage.save(file, "uploads/products")
        return success_response({"image_url": image_url, "storage_key": storage_key})


class H5ApplicationCreateView(APIView):
    permission_classes = [IsEmployeeUser]

    def post(self, request):
        serializer = H5ApplicationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        employee = request.user.employee_profile
        category = serializer.context["category"]

        store_id = serializer.validated_data.get("store_id")
        store = None
        if store_id:
            if not employee_can_access_store(employee, store_id):
                return Response(
                    {"code": 400, "message": "无权在该门店提交", "data": None},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            from apps.stores.models import Store

            store = Store.objects.filter(pk=store_id, is_active=True).first()
            if not store:
                return Response(
                    {"code": 400, "message": "门店不存在或已停用", "data": None},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            store = get_default_store(employee)
            if not store:
                return Response(
                    {"code": 400, "message": "请先选择门店或联系管理员分配门店", "data": None},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        skus_payload = []
        for sku in serializer.validated_data["skus"]:
            images = []
            for idx, img in enumerate(sku["images"]):
                image_url = img.get("image_url") or f"{settings.MEDIA_URL}{img['storage_key']}"
                images.append(
                    {
                        "image_url": image_url,
                        "storage_key": img["storage_key"],
                        "is_primary": img.get("is_primary", idx == 0),
                    }
                )
            skus_payload.append(
                {
                    "name": sku["name"],
                    "size": sku["size"],
                    "price": sku["price"],
                    "sort_order": sku.get("sort_order", 0),
                    "images": images,
                }
            )
        app = create_application(
            category=category,
            store=store,
            employee=employee,
            skus_data=skus_payload,
        )
        data = H5ApplicationSuccessSerializer(
            {
                "success": True,
                "message": "提交成功，工作人员将在后台处理",
                "category_name": app.category_name,
                "sku_count": app.skus.count(),
            }
        ).data
        return success_response(data, status_code=status.HTTP_201_CREATED)


class H5MyApplicationListView(APIView):
    """当前登录员工提交的产品申请列表（分页）。"""

    permission_classes = [IsEmployeeUser]

    def get(self, request):
        employee = request.user.employee_profile
        qs = (
            _employee_applications_qs(employee)
            .annotate(sku_count_anno=Count("skus"))
            .prefetch_related("skus__generations")
            .order_by("-created_at")
        )
        qs = _apply_my_application_filters(qs, request)

        paginator = PageNumberPagination()
        page_qs = paginator.paginate_queryset(qs, request)
        serializer = H5MyApplicationSerializer(
            page_qs, many=True, context={"request": request}
        )
        return success_response(
            {
                "count": paginator.page.paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
                "results": serializer.data,
            }
        )


class H5MyApplicationDetailView(APIView):
    """当前员工自己的申请详情。"""

    permission_classes = [IsEmployeeUser]

    def get(self, request, pk):
        employee = request.user.employee_profile
        sku_qs = ProductSKU.objects.order_by("sort_order", "id").prefetch_related(
            "images", "generations"
        )
        try:
            application = (
                _employee_applications_qs(employee)
                .prefetch_related(Prefetch("skus", queryset=sku_qs))
                .get(pk=pk)
            )
        except Application.DoesNotExist:
            return Response(
                {"code": 404, "message": "申请不存在或无权查看", "data": None},
                status=status.HTTP_404_NOT_FOUND,
            )
        refresh_application_status_from_generations(application)
        application.refresh_from_db()
        serializer = H5ApplicationDetailSerializer(
            application, context={"request": request}
        )
        return success_response(serializer.data)
