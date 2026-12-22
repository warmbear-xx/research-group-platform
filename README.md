# 课题组医学科研网站 — Django 后端

> 从 0 到 1 独立实现的课题组科研协作与成果展示网站后端骨架。
> 本项目用于面试展示：还原真实项目里「数据建模 → 权限 → API → 数据核对 → 联调落地」的完整链路。

**一句话定位**：服务课题组科研协作与成果展示，把分散的成员、论文、项目、资料统一管理，并把自动化数据核对逻辑嵌入上传流程，减少人工核对成本。

---

## 对应我负责的 5 块后端工作

| 我负责的部分 | 代码位置 |
|---|---|
| 1. 数据建模与数据库设计 | `research/models.py` — 7 张表，M2M 显式 through 表保留作者顺序 |
| 2. 账号、登录与权限控制 | `research/api/permissions.py` — 基于 Django auth 的四级角色 RBAC |
| 3. 核心业务接口与 CRUD | `research/api/views.py` + `serializers.py` — 5 组 ViewSet，过滤/搜索/分页 |
| 4. 数据展示与 Python 分析工具衔接 | `research/services/data_audit.py` — 自动化核对服务，上传即触发 |
| 5. 前后端联调与迭代落地 | RESTful API + OpenAPI 契约 + `config/` 部署配置 |

---

## 技术栈

Django 4.2+ · Django REST Framework · django-filter · SQLite（生产可切 PostgreSQL）· Django ORM · pytest/unittest

---

## 架构与请求链路

```mermaid
flowchart LR
    U[浏览器 / 前端] --> AUTH[Django auth<br/>Session + 四级角色 RBAC]
    AUTH --> VT[ViewSet<br/>成员/项目/成果/资料]
    VT --> PERM[CanEditContent<br/>接口级 + 对象级权限]
    PERM --> SER[Serializer<br/>校验 / 序列化]
    SER --> ORM[Django ORM<br/>7 张表]
    VT --> AUDIT[data_audit service<br/>上传即核对]
    AUDIT --> ISSUE[AuditIssue 落库<br/>可追溯 / 可筛选]
    ORM --> DB[(SQLite / PostgreSQL)]

    style U fill:#e8f0fe,stroke:#4285f4
    style PERM fill:#fce8e6,stroke:#ea4335
    style AUDIT fill:#e6f4ea,stroke:#34a853
    style DB fill:#fef7e0,stroke:#f9ab00
```

请求链路：`鉴权 → ViewSet 分发 → 接口级权限 → 对象级权限 → Serializer 校验 → ORM 读写`。
资料上传额外经过 `data_audit` 核对服务，问题落库成 `AuditIssue`，老师可在后台按状态筛选复核。

---

## 数据模型设计（面试重点）

```
Profile  ──1:1── User        # 角色扩展：admin / mentor / student / guest
Member   ──1:1── Profile     # 课题组成员
Project  ──N:1── Member      # 项目负责人
Publication ──M:N── Member   # 论文，经 Authorship 中间表（保留作者顺序 + 通讯作者标记）
Document ──N:1── User        # 上传的资料文件
AuditIssue ──N:1── Document  # 自动核对发现的问题
```

**几个设计决策（被追问时这样答）**：

1. **不自己造用户系统**，用 Django 内置 `User` + `OneToOne Profile` 扩展角色。理由：认证/密码/会话是成熟能力，复用框架、只加领域字段，减少 bug 面。
2. **作者关系用显式 through 表** `Authorship`，而不是简单 M2M。理由：学术场景里作者顺序和通讯作者有业务含义，中间表能存 `order` 和 `is_corresponding`，并加唯一约束防止重复署名。
3. **核对结果落库**（`Document.audit_status` + `AuditIssue`），而不是核对完就丢。理由：可追溯、可按状态筛选、便于老师复核，也方便批量回填时复用。
4. **索引**：`Publication(year, pub_type)` 联合索引，因为成果展示高频按年份/类型筛选。

---

## 权限设计

| 角色 | 读 | 写 |
|---|---|---|
| 访客（未登录） | ✅ | ❌ |
| 学生 | ✅ | ✅ 仅自己上传的资料 |
| 导师 | ✅ | ✅ 全部内容 |
| 管理员 | ✅ | ✅ 全部 + 审计问题 |

实现：`CanEditContent` 权限类在 `has_permission` 做角色判断，在 `has_object_permission` 做对象级归属判断（学生只能改自己的上传）。`IsAdminOrReadOnly` 用于敏感接口（原始审计问题）。

---

## API 一览

前缀 `/api/`，DRF router 自动生成：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST | `/api/members/` | 成员列表 / 新增 |
| GET/POST | `/api/projects/` | 项目列表（支持 `?status=ongoing` 过滤）/ 新增 |
| GET/POST | `/api/publications/` | 成果列表（支持 `?year=&pub_type=` 过滤、搜索、排序）/ 新增 |
| GET/POST | `/api/documents/` | 资料列表（`?audit_status=` 过滤）/ 上传（自动触发核对）|
| GET | `/api/audit-issues/` | 审计问题（仅管理员）|

所有列表默认分页，每页 10 条。

### 接口响应示例（契约示意）

成果列表 `GET /api/publications/?year=2025&pub_type=journal`：

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 12,
      "title": "A Novel Method for ...",
      "year": 2025,
      "pub_type": "journal",
      "authors": [
        {"member": 3, "name": "张三", "order": 1, "is_corresponding": true},
        {"member": 7, "name": "李四", "order": 2, "is_corresponding": false}
      ]
    }
  ]
}
```

`authors` 来自显式 `Authorship` 中间表，保留了作者顺序和通讯作者标记——这是简单 M2M 做不到的。

资料上传 `POST /api/documents/` 后，响应里带核对状态，问题可通过 `/api/audit-issues/` 查询：

```json
{
  "id": 30, "title": "实验数据汇总", "filename": "data.xlsx",
  "audit_status": "warning",
  "issues": [
    {"level": "warning", "field": "category", "message": "未填写材料分类，可能影响汇总口径"}
  ]
}
```

> 注：以上为接口契约示意；本机 DRF 预装包不完整，完整 API 测试需在正常 DRF 环境运行（见下方测试说明）。

---

## 本地运行

```bash
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

访问 `http://127.0.0.1:8000/api/`，或 Django Admin `/admin/`。

测试分两组：

```bash
# 核心测试：只依赖 Django，覆盖数据模型、作者顺序、角色默认、核对服务
DJANGO_SETTINGS_MODULE=config.test_settings python manage.py test research.tests.test_core

# 完整 API 测试：需要完整的 DRF 环境（含 rest_framework.views/utils）
python manage.py test research
```

`test_core` 覆盖：数据核对服务的正常/异常路径、M2M 作者顺序、审计问题关联、角色默认、成果按年份排序。
`test_api` 覆盖：访客只读/管理员可写、上传触发核对、异常文件生成审计问题、模型字段校验（需完整 DRF）。

> 说明：本机的 DRF 预装包不完整（缺 `views`/`utils` 模块），因此用 `config/test_settings.py`
> 提供轻量配置让核心测试可独立运行；在正常安装 DRF 的环境中两组测试都可直接跑。

---

## 数据核对工具（对应简历里"800+ 份材料、效率提升 40%"）

`research/services/data_audit.py` 是从独立 Python 工具里抽出的纯函数：

- 检查标题、文件类型白名单、文件大小、分类口径；
- 返回结构化的 `Issue(level, field_name, message)` 和 `audit_status`；
- 上传时由 `DocumentViewSet.perform_create` 在一个事务里写入文档 + 审计问题。

**为什么这样设计（面试话术）**：
把核对逻辑做成可复用的 service，而不是脚本里的硬编码。这样同一套规则既能在上传时实时跑，也能用 management command 对历史材料批量回填；规则改动只改一处。这正体现了我把「数据处理与分析」能力工程化落地的思路。

---

## 部署说明（真实项目做法）

- 开发：SQLite + `runserver`；
- 生产：PostgreSQL + Gunicorn + Nginx，静态资源 `collectstatic` 后由 Nginx 托管，媒体文件走对象存储；
- 配置：`SECRET_KEY` / `DEBUG` / `ALLOWED_HOSTS` 全部环境变量注入，代码里只有开发默认值；
- 迭代：根据老师和同学反馈快速调整字段与展示接口，前端通过统一 JSON 契约联调。

---

## 诚实说明

- 这是**还原版骨架**，用于展示设计思路与代码组织，不是原始生产代码（涉及课题组数据未放出）。
- SQLite 是为本地零配置；真实项目生产库用 PostgreSQL。
- 认证沿用 Django Session/Token，未引入 JWT；真实项目如有多端可换 SimpleJWT。
