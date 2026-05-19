from django.contrib.auth import authenticate, get_user_model
from django.db import transaction

from .models import Employee, EmployeeStatus, EmployeeStore, Store

User = get_user_model()


class EmployeeAuthError(Exception):
    pass


def employee_login(*, employee_no: str = "", password: str = "") -> Employee:
    password = (password or "").strip()
    if not password:
        raise EmployeeAuthError("请输入密码")

    employee_no = (employee_no or "").strip()
    if not employee_no:
        raise EmployeeAuthError("请输入工号")

    employee = Employee.objects.select_related("user").filter(employee_no=employee_no).first()
    if not employee:
        raise EmployeeAuthError("账号不存在")
    if employee.status != EmployeeStatus.ACTIVE:
        raise EmployeeAuthError("账号已停用，请联系管理员")

    user = authenticate(username=employee.user.username, password=password)
    if not user:
        raise EmployeeAuthError("密码错误")
    return employee


def get_employee_stores(employee: Employee) -> list[dict]:
    links = (
        EmployeeStore.objects.filter(employee=employee, store__is_active=True)
        .select_related("store")
        .order_by("-is_default", "store__name")
    )
    return [
        {
            "id": link.store_id,
            "code": link.store.code,
            "name": link.store.name,
            "address": link.store.address,
            "is_default": link.is_default,
        }
        for link in links
    ]


def get_default_store(employee: Employee) -> Store | None:
    link = (
        EmployeeStore.objects.filter(employee=employee, store__is_active=True, is_default=True)
        .select_related("store")
        .first()
    )
    if link:
        return link.store
    link = (
        EmployeeStore.objects.filter(employee=employee, store__is_active=True)
        .select_related("store")
        .order_by("id")
        .first()
    )
    return link.store if link else None


def employee_can_access_store(employee: Employee, store_id: int) -> bool:
    return EmployeeStore.objects.filter(
        employee=employee, store_id=store_id, store__is_active=True
    ).exists()


@transaction.atomic
def set_employee_default_store(employee: Employee, store_id: int) -> Store:
    if not employee_can_access_store(employee, store_id):
        raise ValueError("无权访问该门店")
    EmployeeStore.objects.filter(employee=employee).update(is_default=False)
    EmployeeStore.objects.filter(employee=employee, store_id=store_id).update(is_default=True)
    store = Store.objects.get(pk=store_id)
    return store


@transaction.atomic
def sync_employee_stores(
    employee: Employee,
    store_ids: list[int],
    *,
    default_store_id: int | None = None,
) -> None:
    store_ids = list(dict.fromkeys(store_ids))
    if not store_ids:
        EmployeeStore.objects.filter(employee=employee).delete()
        return

    active_ids = set(
        Store.objects.filter(pk__in=store_ids, is_active=True).values_list("pk", flat=True)
    )
    if len(active_ids) != len(store_ids):
        raise ValueError("存在无效或已停用的门店")

    if default_store_id and default_store_id not in active_ids:
        raise ValueError("默认门店必须在已选门店中")

    EmployeeStore.objects.filter(employee=employee).exclude(store_id__in=active_ids).delete()
    for sid in active_ids:
        EmployeeStore.objects.get_or_create(employee=employee, store_id=sid)

    EmployeeStore.objects.filter(employee=employee).update(is_default=False)
    default_id = default_store_id or next(iter(active_ids))
    EmployeeStore.objects.filter(employee=employee, store_id=default_id).update(is_default=True)


@transaction.atomic
def create_employee(
    *,
    employee_no: str,
    name: str,
    phone: str = "",
    password: str,
    status: str = EmployeeStatus.ACTIVE,
    store_ids: list[int] | None = None,
    default_store_id: int | None = None,
) -> Employee:
    employee_no = employee_no.strip()
    if Employee.objects.filter(employee_no=employee_no).exists():
        raise ValueError("工号已存在")
    if phone and Employee.objects.filter(phone=phone).exists():
        raise ValueError("手机号已存在")
    if User.objects.filter(username=employee_no).exists():
        raise ValueError("系统用户名冲突")

    user = User.objects.create_user(username=employee_no, password=password, is_staff=False)
    employee = Employee.objects.create(
        user=user,
        employee_no=employee_no,
        name=name.strip(),
        phone=(phone or "").strip(),
        status=status,
    )
    if store_ids:
        sync_employee_stores(employee, store_ids, default_store_id=default_store_id)
    return employee


@transaction.atomic
def update_employee(
    employee: Employee,
    *,
    name: str | None = None,
    phone: str | None = None,
    password: str | None = None,
    status: str | None = None,
    store_ids: list[int] | None = None,
    default_store_id: int | None = None,
) -> Employee:
    if name is not None:
        employee.name = name.strip()
    if phone is not None:
        phone = phone.strip()
        if phone and Employee.objects.filter(phone=phone).exclude(pk=employee.pk).exists():
            raise ValueError("手机号已存在")
        employee.phone = phone
    if status is not None:
        employee.status = status
    employee.save()

    if password:
        employee.user.set_password(password)
        employee.user.save(update_fields=["password"])

    if store_ids is not None:
        sync_employee_stores(employee, store_ids, default_store_id=default_store_id)
    elif default_store_id is not None:
        set_employee_default_store(employee, default_store_id)

    return employee
