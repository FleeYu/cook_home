# 家常点餐 🍱

家庭版点餐系统（前后端分离）：手机浏览器点菜，自动按菜谱计算成本、扣减库存、统计每月伙食预算。

- **后端**：Python Flask，纯 JSON API（本仓库根目录）
- **前端**：Vue 3 + Vite 单页应用（`frontend/`），移动端底部三 Tab
- **视觉**：「厨房小黑板 + 家用账本」主题（瓦黑绿/纸灰白/灯笼红/青瓷绿），标题与菜名为楷体
  （加载 [LXGW 文楷屏显版](https://github.com/lxgw/LxgwWenKai-Screen) CDN，离线时自动回退系统楷体/黑体）
- **食材配图**：按名称关键词自动匹配 emoji，显示 [Fluent Emoji 3D](https://github.com/microsoft/fluentui-emoji)（微软开源，MIT 协议）
  立体贴纸。贴纸已下载到本地 `frontend/public/emoji/`（共 76 张，随构建一起部署，**完全离线可用**）；
  个别缺失文件自动降级 Twemoji（CC-BY 4.0）→ 系统 emoji 字符。
  关键词与文件映射见 `frontend/src/ingredientPic.js`；补图/加图改映射后运行 `python download_emoji.py` 即可（可重复执行，已下载的跳过）

## 功能

| Tab | 功能 |
|-----|------|
| 🍱 菜单 | 按分类浏览菜品；可给菜品拍一张照片（自动压缩）；点开看食材明细（用量/单价/小计/成本合计）；一键点菜，自动扣库存 |
| 🥬 食材 | 家庭现有食材库存、单价与价值汇总；新增/编辑/删除食材；库存为负表示缺口，提示需要采购 |
| 💰 预算 | 按月设置伙食预算；实时统计已花费、剩余可用、进度条；本月点餐记录可撤销（回补库存） |

**核心联动**：菜品成本 = Σ(食材用量 × 食材单价)，改食材单价后所有菜品成本实时更新；
点菜时按当前单价快照记账并扣减库存，撤销订单则回补。

## 目录结构

```
cook_home/
├── app.py               # Flask 入口：JSON API + 托管 frontend/dist
├── models.py            # 数据模型（食材/菜品/菜谱关联/点餐/预算）
├── config.py            # 数据库配置（读环境变量）
├── schema.sql           # MariaDB/MySQL 建表脚本
├── seed_demo.py         # 演示数据
├── smoke_test.py        # 后端 API 自测脚本
└── frontend/            # Vue 3 前端
    ├── index.html
    ├── vite.config.js   # 开发模式把 /api 代理到 Flask:5000
    └── src/
        ├── App.vue      # 外壳：顶栏/Tab栏/弹窗/Toast
        ├── store.js     # 全局状态 + 业务动作
        ├── api.js       # 请求封装
        ├── views/       # 菜单 / 食材 / 预算 三个页面
        └── components/  # 菜品详情/表单等弹窗
```

## 快速开始

1. **准备数据库**（MariaDB / MySQL 通用）：

   ```sql
   CREATE DATABASE cook_home DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   -- 可选：创建专用账号
   CREATE USER 'cook'@'%' IDENTIFIED BY '你的密码';
   GRANT ALL ON cook_home.* TO 'cook'@'%';
   ```
   建表脚本见 `schema.sql`（直接运行 `python app.py` 也会自动建表）。

2. **配置连接**（环境变量，任选一种方式）：

   ```bash
   # 方式一：完整连接串
   set COOK_DATABASE_URL=mysql+pymysql://cook:你的密码@127.0.0.1:3306/cook_home?charset=utf8mb4

   # 方式二：分开配置（默认 root / 空密码 / 127.0.0.1:3306 / cook_home）
   set COOK_DB_PASSWORD=你的密码
   ```

3. **安装依赖**：

   ```bash
   pip install -r requirements.txt          # 后端
   cd frontend && npm install && cd ..      # 前端
   ```

4. **运行（二选一）**：

   ```bash
   # 生产模式：构建前端后由 Flask 一并托管（手机访问只需 5000 端口）
   cd frontend && npm run build && cd ..
   python seed_demo.py    # 可选：演示数据（10 种食材、6 道菜、9 月预算）
   python app.py          # 打开 http://<电脑IP>:5000

   # 开发模式：前后端分离热更新（改前端代码实时生效）
   python app.py                # 终端 1：API 在 5000
   cd frontend && npm run dev   # 终端 2：页面在 5173，/api 自动代理
   ```

5. **手机访问**：手机连同一 Wi-Fi，浏览器打开 `http://<电脑IP>:5000`（电脑用 `ipconfig` 查 IP）。
   开发模式的 5173 端口需 `vite --host` 才能局域网访问。首次如被 Windows 防火墙拦截，允许 Python 通过即可。

## 其他说明

- `python smoke_test.py`：接口自测（用临时 SQLite 跑通全部 API，不依赖数据库密码）
- 月份汇总按自然月统计；预算页可用 ‹ › 按钮查看历史月份
- 单价支持 4 位小数（适配"元/克"类小单位）；金额展示保留 2 位
- 菜品照片存放在 `uploads/` 目录（自动压缩到长边 1280px，需 Pillow：`pip install Pillow`），
  上传/删除接口为 `POST/DELETE /api/dishes/<id>/image`，重复上传自动清理旧图
- 若菜谱食材被删除，菜品明细中对应行自动移除，成本自动重算
- 注意：Windows 下 Python 自带的 MIME 表可能把 .js 判为 text/plain，`app.py` 里已强制修正，
  否则 Vue 构建产物（ES module）会被浏览器拒绝执行
