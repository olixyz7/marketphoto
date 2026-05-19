# MarketPhoto

超市拍品 AI 电商图系统。员工通过 H5 提交商品实拍图和 SKU 信息，管理后台完成审核后触发异步生图任务，并在后台完成结果预览、筛选和下载。

## 功能概览

- 员工 H5：门店登录、类目选择、SKU 批量录入、实拍图上传、提交结果查看。
- 管理后台：申请列表、申请详情、审核通过/驳回、生图记录筛选、结果预览。
- 生图服务：支持本地 Mock 生图，也支持通过 Packy/OpenAI 兼容接口切换真实生图。
- 基础配置：类目、提示词、系统配置、门店与员工账号演示数据。

## 技术栈

| 模块 | 技术 |
| --- | --- |
| 后端 | Django 5、Django REST Framework、Celery |
| 员工 H5 | Vue 3、Vite、Vant 4 |
| 管理后台 | Vue 3、Vite、Element Plus |
| 数据库 | SQLite 默认，可通过 `DATABASE_URL` 切换 MySQL |
| 任务队列 | Redis + Celery，开发环境可切换为同步执行 |

## 目录结构

```text
marketphoto/
├── backend/                 # Django API、Celery 任务、业务模型
│   ├── apps/                # 业务应用：账号、门店、申请、类目、生图、提示词、系统配置
│   ├── config/              # Django/Celery 项目配置
│   ├── .env.example         # 后端环境变量模板
│   └── requirements.txt     # Python 依赖
├── frontend/
│   ├── h5/                  # 员工端 H5
│   └── admin/               # 管理后台
├── 产品文档.md
├── 产品文档.html
└── 开发文档.md
```

> `photos/` 和 `scripts/` 为本地资料/辅助脚本目录，已加入 `.gitignore`，不会随仓库提交。

## 环境要求

- Python 3.10+
- Node.js 18+
- npm 9+
- Redis 6+（异步 Celery 模式需要；本地同步模式可不启动 Redis）

## 本地启动

### 1. 启动后端

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_data
python manage.py runserver 0.0.0.0:8000
```

如果本机没有 Redis，编辑 `backend/.env`：

```env
CELERY_TASK_ALWAYS_EAGER=True
```

如果使用 Redis + Celery 异步任务，另开一个终端启动 worker：

```bash
cd backend
source .venv/bin/activate
celery -A config worker -l info
```

### 2. 启动员工 H5

```bash
cd frontend/h5
npm install
npm run dev
```

默认访问地址：`http://localhost:5173`

### 3. 启动管理后台

```bash
cd frontend/admin
npm install
npm run dev
```

默认访问地址：`http://localhost:5174`

## 默认演示账号

| 端 | 账号 | 密码 |
| --- | --- | --- |
| 管理后台 | `admin` | `admin123456` |
| 员工 H5 | `E10001` | `emp123456` |

执行 `python manage.py seed_data` 会创建或重置演示数据，包括默认账号密码、门店、类目、提示词和系统配置。

## 核心流程

1. 员工 H5 登录后选择门店、类目并录入 1-10 个 SKU。
2. 员工上传商品实拍图并提交拍品申请。
3. 管理后台查看申请详情，选择通过或驳回。
4. 审核通过后创建生图任务，Mock/真实 Provider 生成电商图。
5. 管理后台在生图记录中筛选、预览、下载结果；失败任务可重新生成。

## 环境变量

后端环境变量位于 `backend/.env`，模板见 `backend/.env.example`。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DEBUG` | `True` | Django 调试模式 |
| `SECRET_KEY` | `change-me-in-production` | Django 密钥，生产环境必须替换 |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | 允许访问的 Host |
| `DATABASE_URL` | `sqlite:///db.sqlite3` | 数据库连接，支持 SQLite/MySQL |
| `MEDIA_ROOT` | `media` | 本地上传与生成文件目录 |
| `CELERY_BROKER_URL` | `redis://127.0.0.1:6379/0` | Celery Broker |
| `CELERY_TASK_ALWAYS_EAGER` | `False` | `True` 表示同步执行任务 |
| `IMAGE_GENERATION_PROVIDER` | `mock` | 生图 Provider：`mock`、`packy` 或 `openai` |
| `OPENAI_API_KEY` | 空 | Packy/OpenAI 兼容接口令牌 |
| `OPENAI_API_BASE` | `https://www.packyapi.com` | 生图接口 Base URL |
| `OPENAI_IMAGE_MODEL` | `gpt-image-2` | 生图模型 |
| `MAX_UPLOAD_SIZE_MB` | `10` | 单文件上传大小限制 |

### Packy 生图配置示例

```env
IMAGE_GENERATION_PROVIDER=packy
OPENAI_API_KEY=你的_sora_分组令牌
OPENAI_API_BASE=https://www.packyapi.com
OPENAI_IMAGE_MODEL=gpt-image-2
OPENAI_IMAGE_SIZE=1024x1024
OPENAI_IMAGE_QUALITY=high
OPENAI_IMAGE_OUTPUT_FORMAT=png
OPENAI_IMAGE_RESPONSE_FORMAT=url
OPENAI_IMAGE_INPUT_FIDELITY=high
CELERY_TASK_ALWAYS_EAGER=False
```

## API 入口

| 入口 | 说明 |
| --- | --- |
| `/api/h5/` | 员工端 API |
| `/api/admin/` | 管理端 API，需携带 `Authorization: Token <token>` |
| `POST /api/admin/auth/login` | 管理后台登录 |
| `/media/` | 本地媒体文件访问 |

## 常用命令

```bash
# 后端迁移
cd backend && python manage.py migrate

# 重置演示数据
cd backend && python manage.py seed_data

# H5 构建
cd frontend/h5 && npm run build

# 管理后台构建
cd frontend/admin && npm run build
```

## 提交规范

- 不提交密钥、数据库、上传文件、虚拟环境、构建产物。
- `backend/.env` 仅本地使用，新增配置请同步更新 `backend/.env.example`。
- `photos/`、`scripts/` 仅保留在本地，不进入 Git 仓库。
- 修改接口、环境变量或启动流程时，同步更新本文档。
