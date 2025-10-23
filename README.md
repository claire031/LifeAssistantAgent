# LifeAssistantAgent

一个面向个人生活管理的多智能体应用。通过“总协调智能体”统筹健身与用药子智能体，生成结构化日程（JSON），自动处理时间冲突，并在事件开始前进行提醒。项目同时提供命令行/脚本运行与 Web API + 简易前端两种使用方式。

## 功能特性
- 多智能体协作：
  - `Life Assistant Agent` 总协调与决策。
  - `Fitness Trainer Agent` 健身与饮食建议。
  - `Pharmacist Agent` 用药记录与轻微医疗事件建议。
- 结构化日程生成：统一输出 `title, category, start_time, end_time|duration_minutes, details, reminder_minutes_before`。
- 时间冲突自动化处理：按优先级（用药＞运动＞其他）顺延低优先级事件，保留备注。
- 事件提醒：在开始前指定分钟数于控制台打印提醒信息。
- Web API 与前端演示：`FastAPI` 提供 `/api/plan` 与 `/api/remind`，`frontend/index.html` 可一键体验。
- 容错与后备策略：当智能体或解析失败时，使用规则型本地后备生成基础日程。

## 环境要求
- Python 3.10+（建议）
- 需要网络访问 DeepSeek 模型（或配置本地/私有化网关）
- 依赖：`fastapi`, `uvicorn`, `python-dotenv`, `httpx`, `pydantic`
- 智能体框架：代码引用了 `agents` 与 `agents.extensions.models.litellm_model`，请确保可用；若无法使用，Web API 会自动切换为直接调用 DeepSeek 的后备方案。

## 安装与配置
1. 克隆或下载本项目后，在项目根目录创建并激活虚拟环境（Windows）：
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```
2. 安装依赖：
   ```powershell
   pip install fastapi uvicorn python-dotenv httpx pydantic
   # 若你使用智能体框架，还需安装或确保可用：agents（或你的等效实现）
   ```
3. 配置环境变量。在项目根目录 `.env` 中写入：
   ```env
   DEEPSEEK_API_KEY=你的DeepSeek密钥
   # 可选项
   DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
   DEEPSEEK_MODEL=deepseek-chat
   ```

## 使用方式

### 方式一：脚本运行（本地控制台提醒）
- 在项目根目录运行：
  ```powershell
  python LifeAssistantAgent.py
  ```
- 程序会：
  - 调用总协调智能体，生成结构化日程。
  - 自动解析并顺序化事件，解决冲突。
  - 打印日程表与提示信息。
  - 后台启动提醒任务，到对应时间点于控制台打印提醒。

### 方式二：Web API + 前端演示
1. 启动服务：
   ```powershell
   uvicorn web_server:app --reload --port 8000
   ```
2. 打开浏览器访问：`http://localhost:8000/`
3. 在页面中输入你的需求，选择“规划周期（day/week/month/quarter）”与“起始日期”，点击“生成结构化日程”。
4. 生成后可点击“启动提醒任务”，后台将按事件时间打印提醒（在运行服务的控制台）。

## API 说明

- `GET /api/health`
  - 返回服务状态与是否加载了本地智能体库：
  - 响应示例：
    ```json
    { "status": "ok", "agent_lib": true }
    ```

- `POST /api/plan`
  - 请求体：
    ```json
    {
      "prompt": "你的近期事件或需求",
      "horizon": "week",   // 可选：day|week|month|quarter，默认week
      "start_date": "2025-10-24" // 可选：ISO日期或日期时间
    }
    ```
  - 响应（简化示例）：
    ```json
    {
      "events": [
        {
          "title": "晚间有氧运动",
          "category": "运动",
          "start_time": "2025-10-24T19:00:00+08:00",
          "end_time": "2025-10-24T19:30:00+08:00",
          "details": "中等强度有氧",
          "reminder_minutes_before": 15,
          "notes": "（为避免时间冲突已自动调整）"
        }
      ],
      "raw_output": "LLM原始文本输出",
      "base_now": "提交时间ISO",
      "timezone": "本地时区",
      "plan_horizon": "week",
      "plan_start": "起始日期ISO",
      "plan_days": 7,
      "error_message": null
    }
    ```
  - 逻辑说明：
    - 优先尝试通过本地 `LifeAssistantAgent` 运行；失败时自动改为 `DeepSeek` 直连后备。
    - 解析与冲突处理具备容错，若解析失败将回退为规则型本地日程。

- `POST /api/remind`
  - 请求体：`events` 为 `EventItem` 数组（可直接从 `/api/plan` 的返回里取）：
    ```json
    {
      "events": [
        {
          "title": "服用维生素C一片",
          "category": "用药",
          "start_time": "2025-10-24T08:30:00+08:00",
          "end_time": "2025-10-24T08:35:00+08:00",
          "details": "配温水",
          "reminder_minutes_before": 5
        }
      ]
    }
    ```
  - 响应：
    ```json
    { "status": "started" }
    ```
  - 服务将以后台任务方式调度提醒，提醒内容打印到服务控制台。

## 事件结构（EventItem）
- `title`: 事件标题。
- `category`: 事件类别，建议使用中文值以适配优先级：`用药`、`运动`、`饮食`、`其他`。
- `start_time`: 开始时间，ISO8601，建议带时区。
- `end_time`: 结束时间（与 `duration_minutes` 互斥）。
- `duration_minutes`: 时长（分钟，缺省则按默认推断）。
- `details`: 事件细节说明。
- `reminder_minutes_before`: 提前提醒分钟数（默认 10）。
- `notes`: 备注信息（如自动调整冲突时追加）。

## 目录结构
```
LifeAssistantAgent/
├── LifeAssistantAgent.py      # 多智能体编排，脚本运行入口
├── web_server.py              # FastAPI 服务与后备策略
├── schedule_utils.py          # 事件模型、解析、冲突处理与提醒
├── frontend/
│   └── index.html             # 简易前端演示页面
└── .env                       # 环境变量（需手动创建）
```

## 常见问题
- 无法导入 `agents` 或 `litellm_model`：
  - Web API 会自动降级为 `DeepSeek` 直连模式；脚本模式需自行确保相关库可用。
- 提醒没有系统弹窗？
  - 当前实现为控制台打印提醒；如需系统通知请自行扩展（如 Windows Toast）。
- 时间/时区解析报错：
  - `schedule_utils` 已做宽松解析并默认本地时区；建议传入完整 `ISO8601` 字符串含时区。
- 类别优先级不生效：
  - 请确保 `category` 使用中文类别（如 `用药`、`运动`），否则将按“其他”处理。

## 开发建议
- 若你希望替换为其他模型或网关：通过 `.env` 配置 `DEEPSEEK_BASE_URL` 与 `DEEPSEEK_MODEL`。
- 可在 `LifeAssistantAgent.py` 中调整子智能体的职责说明以贴近你的场景。
- 若需将提醒迁移为统一的通知中心或持久化任务队列，请将 `schedule_utils.schedule_reminders` 改造为服务化方案（如 Celery/APScheduler）。