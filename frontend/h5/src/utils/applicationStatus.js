/** 员工 H5 仅三种单据状态 */

export const EMPLOYEE_STATUSES = ["pending", "rejected", "approved"];

export const STATUS_HINTS = {
  pending: "工作人员正在审核，请耐心等待",
  rejected: "可重新提交新的申请",
  approved: "审核已通过，请留意后续处理结果",
};

export function displayStatus(item) {
  const s = item?.employee_status || item?.status || "";
  if (s === "pending" || s === "rejected") return s;
  if (["approved", "generating", "completed", "failed"].includes(s)) return "approved";
  return s;
}

export function displayStatusLabel(item) {
  return item?.employee_status_label || statusLabel(displayStatus(item));
}

export function statusLabel(s) {
  return (
    {
      pending: "待审核",
      rejected: "已驳回",
      approved: "审核通过",
    }[s] || s
  );
}

export function statusTagType(s) {
  return (
    {
      rejected: "danger",
      pending: "warning",
      approved: "success",
    }[displayStatus({ employee_status: s, status: s })] || "primary"
  );
}

/** 我的申请列表 · 状态筛选（仅三态） */
export const STATUS_FILTER_OPTIONS = [
  { text: "全部状态", value: "" },
  { text: "待审核", value: "pending" },
  { text: "已驳回", value: "rejected" },
  { text: "审核通过", value: "approved" },
];

/** 我的申请列表 · 提交时间筛选 */
export const TIME_FILTER_OPTIONS = [
  { text: "全部时间", value: "" },
  { text: "今天", value: "today" },
  { text: "近 7 天", value: "7d" },
  { text: "近 30 天", value: "30d" },
  { text: "本月", value: "month" },
  { text: "自定义", value: "custom" },
];
