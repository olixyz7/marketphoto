<template>
  <div class="page-card">
    <div class="toolbar">
      <el-button type="primary" @click="openDialog()">新增配置</el-button>
      <el-button @click="load">刷新</el-button>
    </div>
    <el-table :data="rows" v-loading="loading" stripe>
      <el-table-column prop="key" label="配置键" width="220" />
      <el-table-column prop="value" label="值" show-overflow-tooltip />
      <el-table-column prop="description" label="说明" width="280" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button v-if="!isReadOnly(row.key)" link type="primary" @click="openDialog(row)">
            编辑
          </el-button>
          <el-button v-if="!isNonDeletable(row.key)" link type="danger" @click="onDelete(row)">
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="visible" :title="form.key && !isNew ? '编辑配置' : '新增配置'" width="520px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="键">
          <el-input v-model="form.key" :disabled="!isNew" placeholder="如 openai_image_size" />
        </el-form-item>
        <el-form-item label="值">
          <el-select
            v-if="form.key === 'openai_image_size'"
            v-model="form.value"
            filterable
            placeholder="选择 Packy 出图尺寸"
            style="width: 100%"
          >
            <el-option
              v-for="opt in packyImageSizeOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
          <el-input
            v-else
            v-model="form.value"
            type="textarea"
            :rows="3"
            :placeholder="valuePlaceholder"
          />
          <p v-if="valueEmptyHint" class="value-hint">{{ valueEmptyHint }}</p>
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="onSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  createSystemConfig,
  deleteSystemConfig,
  listSystemConfigs,
  updateSystemConfig,
} from "../api";

const HIDDEN_CONFIG_KEYS = new Set([
  "image_generation_provider",
  "openai_image_quality",
  "openai_image_output_format",
  "openai_image_input_fidelity",
  "h5_login_mode",
]);

const READ_ONLY_CONFIG_KEYS = new Set(["openai_image_model"]);

const NON_DELETABLE_CONFIG_KEYS = new Set([
  "openai_image_size",
  ...HIDDEN_CONFIG_KEYS,
  ...READ_ONLY_CONFIG_KEYS,
]);

function isReadOnly(key) {
  return READ_ONLY_CONFIG_KEYS.has(key);
}

function isNonDeletable(key) {
  return NON_DELETABLE_CONFIG_KEYS.has(key);
}

const loading = ref(false);
const rows = ref([]);
const visible = ref(false);
const isNew = ref(true);
const form = reactive({ key: "", value: "", description: "" });

/** Packy gpt-image-2 文档允许的尺寸（512x512 低于最小像素预算 655360） */
const PACKY_IMAGE_SIZE_OPTIONS = [
  { value: "auto", label: "auto（自动）" },
  { value: "1024x1024", label: "1024x1024（正方形 1K，默认）" },
  { value: "1536x1024", label: "1536x1024（横向 3:2）" },
  { value: "1024x1536", label: "1024x1536（纵向 2:3）" },
  { value: "1536x864", label: "1536x864（横向 16:9）" },
  { value: "2048x2048", label: "2048x2048（正方形 2K）" },
  { value: "2048x1152", label: "2048x1152（横向 2K 宽屏）" },
  { value: "3840x2160", label: "3840x2160（4K 横向）" },
  { value: "2160x3840", label: "2160x3840（4K 纵向）" },
];

const packyImageSizeOptions = PACKY_IMAGE_SIZE_OPTIONS;

const VALUE_FIELD_HINTS = {
  openai_image_size: {
    placeholder: "例如 1024x1024",
    emptyHint:
      "Packy 要求总像素 ≥655360（512×512 不可用）。电商主图常用 1024x1024 或 1536x1024。",
  },
};

const valuePlaceholder = computed(
  () => VALUE_FIELD_HINTS[form.key]?.placeholder || ""
);

const valueEmptyHint = computed(() => {
  if (form.value?.trim()) return "";
  return VALUE_FIELD_HINTS[form.key]?.emptyHint || "";
});

function filterRows(list) {
  return (list || [])
    .filter((row) => !HIDDEN_CONFIG_KEYS.has(row.key))
    .map((row) =>
      row.key === "openai_image_model" ? { ...row, description: "OpenAI 模型名" } : row
    );
}

async function load() {
  loading.value = true;
  try {
    const data = await listSystemConfigs();
    rows.value = filterRows(data.results || data);
  } catch (e) {
    ElMessage.error(errorMessage(e));
  } finally {
    loading.value = false;
  }
}

function openDialog(row) {
  if (row && (HIDDEN_CONFIG_KEYS.has(row.key) || isReadOnly(row.key))) {
    return;
  }
  if (row) {
    isNew.value = false;
    Object.assign(form, row);
  } else {
    isNew.value = true;
    Object.assign(form, { key: "", value: "", description: "" });
  }
  visible.value = true;
}

async function onSave() {
  if (!form.key.trim()) {
    ElMessage.warning("请填写配置键");
    return;
  }
  const key = form.key.trim();
  if (HIDDEN_CONFIG_KEYS.has(key) || READ_ONLY_CONFIG_KEYS.has(key)) {
    ElMessage.warning("该配置键由系统固定，不可通过界面修改");
    return;
  }
  try {
    if (isNew.value) {
      await createSystemConfig({ ...form });
    } else {
      await updateSystemConfig(form.key, { value: form.value, description: form.description });
    }
    visible.value = false;
    ElMessage.success("已保存");
    load();
  } catch (e) {
    ElMessage.error(errorMessage(e));
  }
}

function errorMessage(err) {
  if (typeof err === "string") return err;
  return err?.message || "操作失败";
}

async function onDelete(row) {
  if (isNonDeletable(row.key)) {
    ElMessage.warning("该配置项为系统内置，不可删除");
    return;
  }
  try {
    await ElMessageBox.confirm(`确认删除配置「${row.key}」？`, "提示", { type: "warning" });
  } catch {
    return;
  }
  try {
    await deleteSystemConfig(row.key);
    ElMessage.success("已删除");
    load();
  } catch (e) {
    ElMessage.error(errorMessage(e));
  }
}

onMounted(() => {
  load();
});
</script>

<style scoped>
.value-hint {
  margin: 6px 0 0;
  font-size: 12px;
  color: #909399;
  line-height: 1.5;
}
</style>

