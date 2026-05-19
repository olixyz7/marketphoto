from rest_framework import serializers

from .models import Employee, EmployeeStatus, EmployeeStore, Store


class StoreSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()

    class Meta:
        model = Store
        fields = [
            "id",
            "code",
            "name",
            "address",
            "is_active",
            "employee_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at", "employee_count"]

    def get_employee_count(self, obj):
        if hasattr(obj, "employee_count_anno"):
            return obj.employee_count_anno
        return obj.employee_links.count()


class EmployeeStoreLinkSerializer(serializers.ModelSerializer):
    store = StoreSerializer(read_only=True)
    store_id = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.filter(is_active=True),
        source="store",
        write_only=True,
    )

    class Meta:
        model = EmployeeStore
        fields = ["id", "store", "store_id", "is_default", "created_at"]


class EmployeeListSerializer(serializers.ModelSerializer):
    store_count = serializers.SerializerMethodField()
    default_store_name = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "employee_no",
            "name",
            "phone",
            "status",
            "store_count",
            "default_store_name",
            "created_at",
            "updated_at",
        ]

    def get_store_count(self, obj):
        if hasattr(obj, "store_count_anno"):
            return obj.store_count_anno
        return obj.store_links.count()

    def get_default_store_name(self, obj):
        link = obj.store_links.filter(is_default=True).select_related("store").first()
        if link:
            return link.store.name
        link = obj.store_links.select_related("store").first()
        return link.store.name if link else ""


class EmployeeDetailSerializer(EmployeeListSerializer):
    stores = serializers.SerializerMethodField()

    class Meta(EmployeeListSerializer.Meta):
        fields = EmployeeListSerializer.Meta.fields + ["stores"]

    def get_stores(self, obj):
        links = obj.store_links.select_related("store").order_by("-is_default", "store__name")
        return [
            {
                "id": link.store_id,
                "code": link.store.code,
                "name": link.store.name,
                "is_default": link.is_default,
            }
            for link in links
        ]


class EmployeeWriteSerializer(serializers.Serializer):
    employee_no = serializers.CharField(max_length=32)
    name = serializers.CharField(max_length=64)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    password = serializers.CharField(max_length=128, required=False, allow_blank=True, write_only=True)
    status = serializers.ChoiceField(choices=EmployeeStatus.choices, default=EmployeeStatus.ACTIVE)
    store_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        allow_empty=True,
    )
    default_store_id = serializers.IntegerField(required=False, allow_null=True)

    def validate_employee_no(self, value):
        return value.strip()


class EmployeeUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=64, required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    password = serializers.CharField(max_length=128, required=False, allow_blank=True, write_only=True)
    status = serializers.ChoiceField(choices=EmployeeStatus.choices, required=False)
    store_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        allow_empty=True,
    )
    default_store_id = serializers.IntegerField(required=False, allow_null=True)


class H5LoginSerializer(serializers.Serializer):
    employee_no = serializers.CharField()
    password = serializers.CharField(write_only=True)


class H5EmployeeProfileSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    employee_no = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    stores = serializers.ListField()
    default_store_id = serializers.IntegerField(allow_null=True)


class H5SetDefaultStoreSerializer(serializers.Serializer):
    store_id = serializers.IntegerField(min_value=1)
