from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.catalog.models import Category
from apps.prompts.models import PromptTemplate
from apps.stores.models import Store
from apps.stores.models import Employee
from apps.stores.services import create_employee, update_employee
from apps.system_config.models import SystemConfig

User = get_user_model()

CATEGORIES = ["饮料", "零食", "日用品", "生鲜", "粮油"]

DEMO_EMPLOYEE_NO = "E10001"
DEMO_EMPLOYEE_PASSWORD = "emp123456"

DEFAULT_PROMPT = (
    "请将超市实拍商品图处理为电商白底主图。"
    "类目：{{category_name}}，商品：{{product_name}}，规格：{{size}}，售价：{{price}}元。"
    "画面干净、商品居中、光线明亮。"
)


class Command(BaseCommand):
    help = "初始化类目、管理员账号、默认 Prompt 模板"

    def handle(self, *args, **options):
        for idx, name in enumerate(CATEGORIES):
            Category.objects.update_or_create(name=name, defaults={"sort_order": idx, "is_active": True})
        self.stdout.write(self.style.SUCCESS(f"类目已就绪：{len(CATEGORIES)} 个"))

        user, created = User.objects.get_or_create(username="admin", defaults={"is_staff": True, "is_superuser": True})
        user.set_password("admin123456")
        user.is_staff = True
        user.is_superuser = True
        user.save()
        self.stdout.write(self.style.SUCCESS("管理员账号 admin / admin123456"))

        PromptTemplate.objects.update_or_create(
            name="全局默认模板",
            category=None,
            defaults={"content": DEFAULT_PROMPT, "is_active": True},
        )
        self.stdout.write(self.style.SUCCESS("默认 Prompt 模板已创建"))

        store_a, _ = Store.objects.update_or_create(
            code="S001",
            defaults={"name": "示例门店 A", "address": "示例地址 A", "is_active": True},
        )
        store_b, _ = Store.objects.update_or_create(
            code="S002",
            defaults={"name": "示例门店 B", "address": "示例地址 B", "is_active": True},
        )
        self.stdout.write(self.style.SUCCESS("示例门店 S001 / S002 已创建"))

        emp = Employee.objects.filter(employee_no=DEMO_EMPLOYEE_NO).first()
        if emp:
            update_employee(
                emp,
                name="示例员工",
                phone="13800138000",
                password=DEMO_EMPLOYEE_PASSWORD,
                store_ids=[store_a.id, store_b.id],
                default_store_id=store_a.id,
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"示例员工已更新 {DEMO_EMPLOYEE_NO} / {DEMO_EMPLOYEE_PASSWORD}（默认门店 {store_a.name}）"
                )
            )
        else:
            try:
                emp = create_employee(
                    employee_no=DEMO_EMPLOYEE_NO,
                    name="示例员工",
                    phone="13800138000",
                    password=DEMO_EMPLOYEE_PASSWORD,
                    store_ids=[store_a.id, store_b.id],
                    default_store_id=store_a.id,
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"示例员工 {emp.employee_no} / {DEMO_EMPLOYEE_PASSWORD}（默认门店 {store_a.name}）"
                    )
                )
            except ValueError as exc:
                self.stdout.write(self.style.WARNING(f"示例员工创建失败：{exc}"))

        configs = [
            ("image_generation_provider", "packy", "生图引擎：mock | packy | openai"),
            ("openai_image_model", "gpt-image-2", "OpenAI 模型名"),
            (
                "openai_image_size",
                "1024x1024",
                "Packy 出图尺寸：auto、1024x1024、1536x1024、1024x1536 等（总像素≥655360，勿用512x512）",
            ),
            ("openai_image_quality", "low", "画质：low | medium | high | auto"),
            ("openai_image_output_format", "jpeg", "输出格式：png | jpeg"),
            ("openai_image_input_fidelity", "high", "图生图保真：high 保留主体"),
        ]
        for key, value, desc in configs:
            SystemConfig.objects.update_or_create(
                key=key, defaults={"value": value, "description": desc}
            )
        self.stdout.write(self.style.SUCCESS(f"系统配置已写入：{len(configs)} 项"))
