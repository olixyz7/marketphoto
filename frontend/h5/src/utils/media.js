/** 将接口返回的图片路径转为可访问 URL（开发环境走 Vite /media 代理） */
export function mediaUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  return url.startsWith("/") ? url : `/${url}`;
}

/** 优先使用接口返回的绝对地址，否则走 mediaUrl */
export function resolveImageUrl(url) {
  return url ? mediaUrl(url) : "";
}
