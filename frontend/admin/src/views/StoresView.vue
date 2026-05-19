<template>
  <div class="page-card">
    <div class="toolbar">
      <el-button type="primary" @click="openDialog()">新增门店</el-button>
      <el-button @click="load">刷新</el-button>
    </div>
    <el-table :data="rows" v-loading="loading" stripe>
      <el-table-column prop="code" label="门店编码" width="120" />
      <el-table-column prop="name" label="门店名称" />
      <el-table-column prop="address" label="地址" show-overflow-tooltip />
      <el-table-column prop="employee_count" label="员工数" width="90" />
      <el-table-column prop="is_active" label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? "启用" : "停用" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openDialog(row)">编辑</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="visible" :title="form.id ? '编辑门店' : '新增门店'" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="门店编码">
          <el-input v-model="form.code" :disabled="!!form.id" placeholder="如 S001" />
        </el-form-item>
        <el-form-item label="门店名称"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="地址"><el-input v-model="form.address" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="form.is_active" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { createStore, deleteStore, listStores, updateStore } from "../api";

const loading = ref(false);
const rows = ref([]);
const visible = ref(false);
const form = reactive({ id: null, code: "", name: "", address: "", is_active: true });

async function load() {
  loading.value = true;
  try {
    const data = await listStores();
    rows.value = data.results || data;
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

function openDialog(row) {
  Object.assign(
    form,
    row || { id: null, code: "", name: "", address: "", is_active: true }
  );
  visible.value = true;
}

async function onSave() {
  if (!form.code.trim() || !form.name.trim()) {
    ElMessage.warning("请填写门店编码和名称");
    return;
  }
  try {
    const payload = {
      code: form.code.trim(),
      name: form.name.trim(),
      address: form.address,
      is_active: form.is_active,
    };
    if (form.id) await updateStore(form.id, payload);
    else await createStore(payload);
    visible.value = false;
    ElMessage.success("已保存");
    load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除门店「${row.name}」？`, "提示", { type: "warning" });
  try {
    await deleteStore(row.id);
    ElMessage.success("已删除");
    load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

onMounted(load);
</script>
