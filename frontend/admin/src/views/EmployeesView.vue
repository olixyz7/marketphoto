<template>
  <div class="page-card">
    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="搜索工号/姓名/手机"
        clearable
        style="width: 220px"
        @keyup.enter="load"
      />
      <el-select v-model="statusFilter" placeholder="状态" clearable style="width: 120px" @change="load">
        <el-option label="启用" value="active" />
        <el-option label="停用" value="disabled" />
      </el-select>
      <el-button type="primary" @click="openDialog()">新增员工</el-button>
      <el-button @click="load">刷新</el-button>
    </div>

    <el-table :data="rows" v-loading="loading" stripe>
      <el-table-column prop="employee_no" label="工号" width="110" />
      <el-table-column prop="name" label="姓名" width="100" />
      <el-table-column prop="phone" label="手机" width="130" />
      <el-table-column prop="default_store_name" label="默认门店" min-width="120" />
      <el-table-column prop="store_count" label="门店数" width="80" />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
            {{ row.status === "active" ? "启用" : "停用" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="180">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openDialog(row)">编辑</el-button>
          <el-button link type="warning" @click="openResetPwd(row)">重置密码</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="visible" :title="form.id ? '编辑员工' : '新增员工'" width="560px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="工号">
          <el-input v-model="form.employee_no" :disabled="!!form.id" />
        </el-form-item>
        <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="手机"><el-input v-model="form.phone" /></el-form-item>
        <el-form-item v-if="!form.id" label="初始密码">
          <el-input v-model="form.password" type="password" show-password />
        </el-form-item>
        <el-form-item v-else label="新密码">
          <el-input v-model="form.password" type="password" show-password placeholder="不修改请留空" />
        </el-form-item>
        <el-form-item label="账号状态">
          <el-radio-group v-model="form.status">
            <el-radio value="active">启用</el-radio>
            <el-radio value="disabled">停用</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="关联门店">
          <el-select v-model="form.store_ids" multiple filterable placeholder="选择门店" style="width: 100%">
            <el-option v-for="s in storeOptions" :key="s.id" :label="`${s.code} · ${s.name}`" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="默认门店">
          <el-select v-model="form.default_store_id" clearable placeholder="默认一个" style="width: 100%">
            <el-option
              v-for="sid in form.store_ids"
              :key="sid"
              :label="storeLabel(sid)"
              :value="sid"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="pwdVisible" title="重置密码" width="400px">
      <el-input v-model="newPassword" type="password" show-password placeholder="新密码" />
      <template #footer>
        <el-button @click="pwdVisible = false">取消</el-button>
        <el-button type="primary" @click="onResetPwd">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  createEmployee,
  deleteEmployee,
  getEmployee,
  listEmployees,
  listStores,
  resetEmployeePassword,
  updateEmployee,
} from "../api";
import { formatDateTime } from "../utils/datetime";

const loading = ref(false);
const rows = ref([]);
const storeOptions = ref([]);
const keyword = ref("");
const statusFilter = ref("");
const visible = ref(false);
const pwdVisible = ref(false);
const resetEmployeeId = ref(null);
const newPassword = ref("");
const form = reactive({
  id: null,
  employee_no: "",
  name: "",
  phone: "",
  password: "",
  status: "active",
  store_ids: [],
  default_store_id: null,
});

function storeLabel(id) {
  const s = storeOptions.value.find((x) => x.id === id);
  return s ? `${s.code} · ${s.name}` : id;
}

watch(
  () => form.store_ids,
  (ids) => {
    if (form.default_store_id && !ids.includes(form.default_store_id)) {
      form.default_store_id = ids[0] || null;
    }
    if (!form.default_store_id && ids.length) {
      form.default_store_id = ids[0];
    }
  }
);

async function loadStores() {
  const data = await listStores({ is_active: true });
  storeOptions.value = data.results || data;
}

async function load() {
  loading.value = true;
  try {
    const params = {};
    if (keyword.value.trim()) params.search = keyword.value.trim();
    if (statusFilter.value) params.status = statusFilter.value;
    const data = await listEmployees(params);
    rows.value = data.results || data;
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

async function openDialog(row) {
  await loadStores();
  if (row) {
    const detail = await getEmployee(row.id);
    const stores = detail.stores || [];
    Object.assign(form, {
      id: detail.id,
      employee_no: detail.employee_no,
      name: detail.name,
      phone: detail.phone || "",
      password: "",
      status: detail.status,
      store_ids: stores.map((s) => s.id),
      default_store_id: stores.find((s) => s.is_default)?.id || stores[0]?.id || null,
    });
  } else {
    Object.assign(form, {
      id: null,
      employee_no: "",
      name: "",
      phone: "",
      password: "",
      status: "active",
      store_ids: [],
      default_store_id: null,
    });
  }
  visible.value = true;
}

async function onSave() {
  if (!form.employee_no.trim() || !form.name.trim()) {
    ElMessage.warning("请填写工号和姓名");
    return;
  }
  if (!form.id && !form.password) {
    ElMessage.warning("请设置初始密码");
    return;
  }
  const payload = {
    employee_no: form.employee_no.trim(),
    name: form.name.trim(),
    phone: form.phone,
    status: form.status,
    store_ids: form.store_ids,
    default_store_id: form.default_store_id,
  };
  if (form.password) payload.password = form.password;
  try {
    if (form.id) await updateEmployee(form.id, payload);
    else await createEmployee(payload);
    visible.value = false;
    ElMessage.success("已保存");
    load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

function openResetPwd(row) {
  resetEmployeeId.value = row.id;
  newPassword.value = "";
  pwdVisible.value = true;
}

async function onResetPwd() {
  if (!newPassword.value) {
    ElMessage.warning("请输入新密码");
    return;
  }
  try {
    await resetEmployeePassword(resetEmployeeId.value, newPassword.value);
    pwdVisible.value = false;
    ElMessage.success("密码已重置");
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除员工「${row.name}」？`, "提示", { type: "warning" });
  try {
    await deleteEmployee(row.id);
    ElMessage.success("已删除");
    load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

onMounted(() => {
  loadStores();
  load();
});
</script>

<style scoped>
.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}
</style>
