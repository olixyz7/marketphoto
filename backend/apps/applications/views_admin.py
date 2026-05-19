from django.db.models import Count
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.exceptions import success_response
from apps.core.permissions import IsAdminUser
from apps.generations.models import GenerationStatus
from apps.generations.progress import (
    compute_generation_progress,
    latest_generation_per_sku,
    refresh_application_status_from_generations,
)
from apps.generations.tasks import run_application_generation, run_sku_generation

from .models import Application, ApplicationStatus, ProductSKU
from .serializers import (
    ApplicationDetailSerializer,
    ApplicationListSerializer,
    RegenerateSkuSerializer,
    RejectSerializer,
)
from .services import approve_application, reject_application


def _generation_lock_message(application: Application) -> str | None:
    if application.status == ApplicationStatus.GENERATING:
        return "正在生图中，请勿重复提交"
    progress = compute_generation_progress(application)
    if progress["running"] > 0 or progress["pending"] > 0:
        return "有 SKU 正在生图，请勿重复提交"
    return None


class ApplicationAdminViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status"]
    search_fields = ["application_no", "store_name", "category_name", "submitter_phone"]
    ordering_fields = ["created_at", "application_no"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = Application.objects.annotate(sku_count_anno=Count("skus")).select_related(
            "employee", "store"
        ).prefetch_related("skus__images", "generations", "skus__generations")
        status_in = self.request.query_params.get("status__in")
        if status_in:
            qs = qs.filter(status__in=[s.strip() for s in status_in.split(",") if s.strip()])
        exclude_status = self.request.query_params.get("exclude_status")
        if exclude_status:
            qs = qs.exclude(status=exclude_status.strip())
        return qs.order_by("-created_at")

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ApplicationDetailSerializer
        return ApplicationListSerializer

    def _detail_response(self, application):
        application = self.get_queryset().get(pk=application.pk)
        progress = compute_generation_progress(application)
        if application.status == ApplicationStatus.GENERATING and progress["all_finished"]:
            refresh_application_status_from_generations(application)
            application.refresh_from_db()
        return success_response(ApplicationDetailSerializer(application).data)

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return success_response(response.data)

    def retrieve(self, request, *args, **kwargs):
        return self._detail_response(self.get_object())

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        application = self.get_object()
        locked = _generation_lock_message(application)
        if locked:
            return Response(
                {"code": 400, "message": locked, "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if application.status not in (ApplicationStatus.PENDING, ApplicationStatus.FAILED):
            return Response(
                {"code": 400, "message": "当前状态不可审核通过", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        approve_application(application, request.user)
        # 整单并发重新生图（含失败后再次点「通过」的场景）
        run_application_generation.delay(application.id, force=True)
        return success_response({"message": "已通过，已提交全部 SKU 并发重新生图"})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        application = self.get_object()
        if application.status != ApplicationStatus.PENDING:
            return Response(
                {"code": 400, "message": "仅待审核申请可驳回", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = RejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reject_application(application, request.user, serializer.validated_data["reason"])
        return self._detail_response(application)

    @action(detail=True, methods=["post"])
    def regenerate(self, request, pk=None):
        application = self.get_object()
        locked = _generation_lock_message(application)
        if locked:
            return Response(
                {"code": 400, "message": locked, "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        progress = compute_generation_progress(application)
        if not progress["all_finished"]:
            return Response(
                {
                    "code": 400,
                    "message": f"尚有 SKU 未完成生图（成功 {progress['success']}/{progress['total_skus']}），不可整单重新生成",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if application.status not in (ApplicationStatus.COMPLETED, ApplicationStatus.FAILED):
            return Response(
                {"code": 400, "message": "当前状态不可重新生成", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )

        application.status = ApplicationStatus.GENERATING
        application.save(update_fields=["status", "updated_at"])
        run_application_generation.delay(application.id, force=True)
        return success_response({"message": "已触发全部 SKU 重新生成"})

    @action(detail=True, methods=["post"], url_path=r"skus/(?P<sku_id>\d+)/regenerate")
    def regenerate_sku(self, request, pk=None, sku_id=None):
        application = self.get_object()
        locked = _generation_lock_message(application)
        if locked:
            return Response(
                {"code": 400, "message": locked, "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if application.status in (ApplicationStatus.PENDING, ApplicationStatus.REJECTED):
            return Response(
                {"code": 400, "message": "待审核或已驳回申请不可生图", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not ProductSKU.objects.filter(pk=sku_id, application=application).exists():
            return Response(
                {"code": 400, "message": "SKU 不属于该申请", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )

        latest = latest_generation_per_sku(application).get(int(sku_id))
        if latest and latest.status in (GenerationStatus.RUNNING, GenerationStatus.PENDING):
            return Response(
                {"code": 400, "message": "该 SKU 正在生成中，请稍候", "data": None},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = RegenerateSkuSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        custom_prompt = serializer.validated_data.get("prompt")

        application.status = ApplicationStatus.GENERATING
        application.save(update_fields=["status", "updated_at"])
        run_sku_generation.delay(
            application.id,
            int(sku_id),
            force=True,
            prompt=custom_prompt,
        )
        return success_response({"message": "已触发该 SKU 重新生成"})
