# 家常点餐

家庭菜单、食材库存和月度伙食账本。前端和后端可以分别安装、启动和部署。

| 目录 | 职责 | 默认开发地址 |
| --- | --- | --- |
| [frontend/](frontend/) | Vue 3 + Vite，页面、样式、字体和默认配图 | [打开菜单](http://localhost:5173) |
| [backend/](backend/) | Flask + SQLAlchemy，业务接口、数据库和用户照片 | [健康检查](http://127.0.0.1:5000/api/health) |

## 在本机运行

从仓库根目录打开两个 PowerShell 终端。首次运行时安装对应依赖。

**终端一 · 后端**

```powershell
cd backend
python -m pip install -r requirements.txt
python app.py
```

**终端二 · 前端**

```powershell
cd frontend
npm install
npm run dev
```

浏览器打开 [http://localhost:5173](http://localhost:5173)。手机在同一局域网时访问 `http://电脑的局域网IP:5173`。Vite 会代理 `/api/` 和 `/uploads/`，手机无需单独连接 5000 端口。后端只提供接口和上传文件，访问 5000 端口的根路径会收到 JSON 404。原来的根目录命令 `python app.py` 仍可单独启动后端。

## 配置和数据

两端的配置文件分别为 [backend/.env.example](backend/.env.example) 和 [frontend/.env.example](frontend/.env.example)。按需复制为各目录下的 `.env`。旧版根目录的后端配置请放入 `backend/.env`。进程环境变量优先，修改后重启对应服务。

- 当前仓库沿用根目录的 `cook_home.db` 和 `uploads/`，无需搬迁。独立部署后端时，默认在后端目录保存数据。可用 `COOK_DATA_DIR` 指向持久化目录，建议使用绝对路径。迁移时数据库和照片应一起备份。
- 未指定数据库时使用 SQLite。首次使用空库可在 `backend/` 下执行 `python seed_demo.py`，写入 10 种食材、6 道菜和当月预算。已有食材时跳过。
- 使用 MySQL / MariaDB 时先创建 `cook_home` 库，再在后端设置 `COOK_DATABASE_URL=mysql+pymysql://用户名:密码@127.0.0.1:3306/cook_home?charset=utf8mb4`。也可以分别设置 `COOK_DB_HOST`、`COOK_DB_PORT`、`COOK_DB_USER`、`COOK_DB_PASSWORD` 和 `COOK_DB_NAME`。完整 URL 优先。后端启动时自动创建缺失的表，手动建表可参考 [schema.sql](backend/schema.sql)。
- [迁移脚本](backend/migrate_sqlite_to_mysql.py) 默认读取数据目录下的 SQLite 文件，可用 `COOK_SQLITE_PATH` 覆盖。**脚本会清空并重写目标 MySQL 库中的业务数据**，仅用于一次性迁移，使用前请备份。

## 独立部署

后端只需要 `backend/`、Python 依赖及数据目录。生产环境在该目录使用 WSGI 服务加载 `app:app`。前端在 `frontend/` 运行 `npm run build`，将生成的 `dist/` 内容部署到静态站点根目录。生产环境可选择以下方式连接。

### 同源代理

保持 `VITE_API_BASE_URL` 为空。参考 [Nginx 配置](frontend/nginx.conf.example)，将 `/api/` 和 `/uploads/` 原样转发至后端，其余路径由静态站点处理。本地 `npm run dev` 和 `npm run preview` 使用 `COOK_PROXY_TARGET` 指定代理目标，默认是 `http://127.0.0.1:5000`。Vite 代理配置不会打包进静态文件。

### 不同域名直连

例如页面在 `https://menu.example.com`，后端在 `https://api.example.com`。

1. 前端在 `frontend/.env.production` 设置 `VITE_API_BASE_URL=https://api.example.com`，地址不含 `/api`。重新构建并部署。请求接口与显示用户照片都会使用该地址。
2. 后端在 `backend/.env` 设置 `COOK_ALLOWED_ORIGINS=https://menu.example.com`，多个完整来源用逗号分隔。重启后端。默认不允许跨域读取。
3. 如需修改本地 Flask 监听地址和端口，使用 `COOK_HOST` 和 `COOK_PORT`。项目未提供用户登录功能，部署时请限制访问范围。数据库密码只放在后端。

## 验证

在 `backend/` 运行 `python smoke_test.py`，使用内存 SQLite 和临时照片目录测试接口、跨域预检、计价、库存与撤销。在 `frontend/` 运行 `npm run build` 后执行 `npm run preview`，打开 [预览页面](http://localhost:4173)，可检验前端构建与代理。

## 功能

- **菜单**支持按分类、菜名和食材查找菜品。随机选菜优先选择食材齐全的菜，调整份数时同步计算用量、缺口和总价。可把多道菜品和主食加入购物车（本地保存，刷新不丢），在购物车里调整份数、填写整单备注并一次结算。`POST /api/orders` 同时支持单菜下单和 `items` 批量下单，整单先合并统计各食材总用量再校验库存；菜谱为空或任一食材不足时整单不成立，返回 409 并列出缺口，库存不会被扣成负数。
- **菜谱库**添加或编辑菜品时可从本地 HowToCook 菜谱库搜索做法，一键填入分类、简介、食材用量和做法步骤，菜品详情页展示步骤。菜谱里本地还没有的食材在保存时自动以零单价、零库存新建；已有食材单位与菜谱不一致时用量留空并提示换算。菜谱库是 [HowToCook](https://github.com/Anduin2017/HowToCook) 解析出的 374 道菜（[backend/data/recipes.json](backend/data/recipes.json)），搜索接口为 `GET /api/recipes/search?q=关键词&limit=8`，按菜名、食材和简介打分（`番茄`/`西红柿`、`土豆`/`马铃薯` 同义词互通）。更新菜谱库时在 `backend/` 执行 `python build_recipes.py <HowToCook 仓库目录>` 重新生成 JSON 并重启后端。
- **冰箱**按采购金额和数量换算单价，库存允许负数。待补货列表展示缺货与用完的食材，库存价值只统计现有存量。
- **账本**支持按月设置预算、查看支出和余额。预算填 0 表示取消。新订单在 `order_usage` 中记录实际扣减量，撤销时按原用量回补，跳过已删除或更改单位的食材。旧订单没有快照时按当前菜谱回补。
- **配图**优先显示上传的照片，上传接口为 `POST /api/dishes/<id>/image`，服务器自动将照片长边缩放到 1280 像素以内。默认配图使用[本地生成的示意图](.design_shots/kitchen-art.md)及 [Fluent Emoji 3D](https://github.com/microsoft/fluentui-emoji)（MIT）。食材贴纸缺失时回退至 Twemoji（CC BY 4.0）或系统表情。补图可在前端目录运行 `python download_emoji.py`。标题使用 [Ma Shan Zheng 字体子集](frontend/public/kitchen/OFL.txt)。
