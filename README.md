# AI 智能起名平台

AI 智能起名平台是一个基于 FastAPI + LangGraph 的智能起名系统，支持人名、企业名、宠物名生成，并提供域名查询、品牌视觉生成、套餐购买、邀请裂变、分销推广、用户管理、客服反馈和账户注销等完整业务能力。

项目由后端服务和前端应用两部分组成：

- 后端：FastAPI + PostgreSQL，负责用户体系、AI 起名流程、套餐计费、分销佣金、管理员接口等业务能力。
- 前端：uni-app + Vue3，包含用户端页面和管理员后台页面。

## 技术栈

### 后端

- FastAPI
- SQLAlchemy
- PostgreSQL
- Redis
- LangGraph
- Alembic
- Docker / Docker Compose

### 前端

- uni-app
- Vue3
- HBuilderX / uni-app 构建体系

## 主要功能

1. 用户注册 / 登录
   - 支持邮箱注册与登录
   - 支持邀请码注册
   - 支持管理员账号识别

2. AI 起名生成
   - 支持人名、企业名、宠物名
   - 支持按性别、字数、行业、风格、寓意等条件生成
   - 支持用户反馈后重新生成

3. 域名可用性查询
   - 支持 `.com`、`.cn`、`.ai` 等域名后缀
   - 可用于企业命名后的品牌域名校验

4. 品牌视觉生成
   - 支持 Logo 概念图生成
   - 支持 Slogan 生成
   - 支持不同视觉风格选择

5. 套餐购买与充值
   - 支持套餐购买
   - 支持余额充值
   - 支持 `test_mode` 测试支付
   - 支持查看剩余权益和订单记录

6. 邀请裂变
   - 用户可生成自己的邀请码
   - 邀请好友注册可获得免费次数
   - 支持邀请数据统计

7. 分销推广
   - 支持推广员套餐
   - 推广员可获得订单 10% 佣金奖励
   - 支持推广收益查看

8. 管理员后台
   - 控制台数据概览
   - 用户管理
   - 订单管理与退款
   - 客服反馈处理
   - 注销请求审核

9. 账户注销
   - 用户可提交账户注销申请
   - 支持 7 天后悔期
   - 管理员可审核注销请求

10. 客服反馈
    - 用户可提交问题或建议
    - 管理员可查看并标记处理状态

## 项目结构

```text
AI_name_project/
├── alembictable/              # Alembic 数据库迁移
├── core/                      # 核心业务逻辑与工具模块
│   ├── auth.py                # 认证与 Token 相关逻辑
│   ├── workflow.py            # AI 起名工作流
│   ├── nametools.py           # 起名相关工具
│   ├── domain_provider.py     # 域名查询能力
│   ├── visual_provider.py     # 视觉生成能力
│   ├── platform_billing.py    # 套餐与计费逻辑
│   └── user_deletion.py       # 用户注销逻辑
├── models/                    # SQLAlchemy 数据模型
├── repository/                # 数据访问层
├── routers/                   # FastAPI 路由
│   ├── auth_router.py         # 注册登录
│   ├── name_router.py         # AI 起名
│   ├── domain_router.py       # 域名查询
│   ├── visual_router.py       # 品牌视觉生成
│   ├── platform_router.py     # 套餐、充值、权益
│   ├── invite_router.py       # 邀请裂变
│   ├── feedback_router.py     # 客服反馈
│   ├── user_router.py         # 用户账户
│   └── admin_router.py        # 管理员后台接口
├── schemas/                   # Pydantic 请求与响应模型
├── settings/                  # 配置模块
├── uploads/                   # 上传文件目录
├── main.py                    # FastAPI 应用入口
├── dependencies.py            # 依赖注入
├── rag_worker.py              # RAG / 知识库相关任务
├── docker-compose.yml         # Docker Compose 配置
├── Dockerfile                 # 后端镜像构建文件
└── requirements.txt           # Python 依赖

take-name-app/
├── components/                # 公共组件
│   └── admin-layout/          # 管理员后台统一布局
├── http/
│   └── http.js                # 前端请求封装
├── pages/
│   ├── index/                 # AI 起名首页
│   ├── login/                 # 用户登录
│   ├── register/              # 用户注册
│   ├── center/                # 个人中心
│   ├── packages/              # 套餐购买
│   ├── invite/                # 我的邀请
│   ├── commission/            # 推广收益
│   ├── distribution/          # 分销推广
│   ├── feedback/              # 客服反馈
│   ├── account-delete/        # 账户注销
│   └── admin/                 # 管理员后台页面
│       ├── login.vue
│       ├── dashboard.vue
│       ├── users.vue
│       ├── orders.vue
│       ├── feedback.vue
│       └── deletions.vue
├── static/                    # 静态资源
├── App.vue                    # 应用入口组件
├── main.js                    # 前端入口
├── manifest.json              # uni-app 应用配置
├── pages.json                 # 页面路由配置
└── uni.scss                   # 全局样式变量
```

## 本地开发

### 1. 启动后端

进入后端目录：

```bash
cd AI_name_project
```

创建并激活虚拟环境：

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

安装依赖：

```bash
pip install -r requirements.txt
```

配置环境变量：

```bash
cp .env.example .env
```

根据实际情况配置 PostgreSQL、Redis、模型服务、邮箱服务等连接信息。

执行数据库迁移：

```bash
alembic upgrade head
```

启动开发服务：

```bash
uvicorn main:app --reload
```

默认服务地址：

```text
http://localhost:8000
```

接口文档地址：

```text
http://localhost:8000/docs
```

### 2. 启动前端

进入前端目录：

```bash
cd take-name-app
```

确认接口地址：

```js
// http/http.js
const BASE_URL = "http://localhost:8000";
```

使用 HBuilderX 打开 `take-name-app`，选择对应平台运行：

- 浏览器运行
- App 运行
- 小程序运行

## Docker 部署

进入后端目录：

```bash
cd AI_name_project
```

启动服务：

```bash
docker compose up -d
```

查看服务状态：

```bash
docker compose ps
```

查看日志：

```bash
docker compose logs -f
```

停止服务：

```bash
docker compose down
```

## 管理员后台

管理员后台页面位于：

```text
take-name-app/pages/admin/
```

包含页面：

- `login.vue`：管理员登录
- `dashboard.vue`：控制台
- `users.vue`：用户管理
- `orders.vue`：订单管理
- `feedback.vue`：反馈管理
- `deletions.vue`：注销请求

管理员接口统一由后端 `/admin` 路由提供，需要登录用户具备管理员权限。

## 常用接口模块

后端接口按业务模块拆分：

- `/auth`：注册、登录、验证码
- `/names`：AI 起名生成与反馈重生成
- `/domains`：域名查询
- `/visuals`：品牌视觉生成
- `/platform`：套餐、充值、权益、订单
- `/invite`：邀请码与邀请统计
- `/feedback`：客服反馈
- `/user`：用户账户与注销
- `/admin`：管理员后台

## 开发说明

- 后端使用 FastAPI 分层结构，路由、模型、数据访问、业务逻辑相互独立。
- 前端使用 uni-app 页面结构，接口统一封装在 `http/http.js`。
- 管理员后台使用统一布局组件，保持菜单、顶部栏、表格、按钮和分页风格一致。
- 测试支付通过 `test_mode` 完成，适合本地开发和演示环境。

