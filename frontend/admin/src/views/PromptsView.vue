<template>
  <div class="page-card">
    <div class="toolbar">
      <el-button type="primary" @click="openDialog()">新增模板</el-button>
    </div>
    <el-table :data="rows" v-loading="loading" stripe>
      <el-table-column prop="name" label="名称" width="160" />
      <el-table-column prop="category_name" label="类目" width="100">
        <template #default="{ row }">{{ row.category_name || "全局" }}</template>
      </el-table-column>
      <el-table-column prop="content" label="内容" show-overflow-tooltip />
      <el-table-column prop="is_active" label="启用" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? "是" : "否" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button link type="primary" @click="openDialog(row)">编辑</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="visible" :title="form.id ? '编辑模板' : '新增模板'" width="560px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="类目">
          <el-select v-model="form.category" clearable placeholder="留空为全局模板">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
          <p v-if="!form.category && form.is_active" class="hint">
            全局模板启用时，其它已启用的全局模板将自动停用。
          </p>
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="form.content" type="textarea" :rows="6" />
          <p class="hint" v-pre>变量：{{category_name}} {{product_name}} {{size}} {{price}}</p>
        </el-form-item>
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
import {
  createPromptTemplate,
  deletePromptTemplate,
  listCategories,
  listPromptTemplates,
  updatePromptTemplate,
} from "../api";

const loading = ref(false);
const rows = ref([]);
const categories = ref([]);
const visible = ref(false);
const form = reactive({ id: null, name: "", category: null, content: "", is_active: true });

async function load() {
  loading.value = true;
  try {
    const [tpls, cats] = await Promise.all([listPromptTemplates(), listCategories()]);
    rows.value = tpls.results || tpls;
    categories.value = cats.results || cats;
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    loading.value = false;
  }
}

function openDialog(row) {
  Object.assign(
    form,
    row || { id: null, name: "", category: null, content: "", is_active: true }
  );
  visible.value = true;
}

async function onSave() {
  try {
    const payload = { ...form, category: form.category || null };
    if (form.id) await updatePromptTemplate(form.id, payload);
    else await createPromptTemplate(payload);
    visible.value = false;
    ElMessage.success("已保存");
    load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

async function onDelete(row) {
  await ElMessageBox.confirm(`确认删除模板「${row.name}」？`, "提示", { type: "warning" });
  try {
    await deletePromptTemplate(row.id);
    ElMessage.success("已删除");
    load();
  } catch (e) {
    ElMessage.error(e.message);
  }
}

onMounted(load);
</script>

<style scoped>
.hint {
  font-size: 12px;
  color: #909399;
  margin: 4px 0 0;
}
</style>
