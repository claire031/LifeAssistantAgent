# LifeAssistantAgent v2.0 - 快速开始指南

## 项目概述

LifeAssistantAgent v2.0 是一个基于多智能体架构的生活管理助手，支持健身、用药、日程管理等功能。

## 核心特性

✅ **显式ReAct推理** - 完整的 Thought → Action → Observation 循环
✅ **Function Calling API** - 结构化工具定义和调用
✅ **MCP Server集成** - 外部工具和服务连接
✅ **现代化前端** - React + Tailwind CSS
✅ **完整评测框架** - 自动化性能和准确率评测
✅ **数据持久化** - SQLite/PostgreSQL支持
✅ **智能冲突解决** - 多策略时间冲突处理
✅ **多渠道通知** - 邮件、短信、推送通知

## 快速开始

### 1. 环境准备

**系统要求**:
- Python 3.10+
- Node.js 18+
- Git

**克隆项目**:
```bash
cd LifeAssistantAgent_v2
```

### 2. 后端设置

**创建虚拟环境**:
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Unix/Mac
source .venv/bin/activate
```

**安装依赖**:
```bash
pip install -r requirements.txt
```

**配置环境变量**:
```bash
cp .env.example .env
```

编辑 `.env` 文件，填入必要的配置：
```env
DEEPSEEK_API_KEY=your_api_key_here
DATABASE_URL=sqlite+aiosqlite:///./lifeassistant.db
SECRET_KEY=your_secret_key_here
```

**初始化数据库**:
```bash
python -c "from backend.models import init_db; import asyncio; asyncio.run(init_db())"
```

**启动后端服务**:
```bash
cd backend
uvicorn main:app --reload --port 8000
```

访问 http://localhost:8000/docs 查看API文档

### 3. 前端设置

**安装依赖**:
```bash
cd frontend
npm install
```

**启动开发服务器**:
```bash
npm run dev
```

访问 http://localhost:5173 查看前端界面

### 4. 运行测试

**单元测试**:
```bash
pytest tests/unit -v
```

**评测框架**:
```bash
python tests/evaluation/run_benchmarks.py --quick
```

## 使用示例

### API调用示例

**生成日程计划**:
```bash
curl -X POST http://localhost:8000/api/plan \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "明天早上8点服用维生素C，中午12点去健身房",
    "horizon": "week",
    "use_react": true
  }'
```

**ReAct推理**:
```bash
curl -X POST http://localhost:8000/api/react/run \
  -H "Content-Type: application/json" \
  -d '{
    "task": "为用户规划明天的健身和饮食计划",
    "context": "用户目标：减脂",
    "max_iterations": 10
  }'
```

**函数调用**:
```bash
curl -X POST http://localhost:8000/api/functions/call \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "function_name": "create_event",
    "arguments": {
      "title": "晨跑",
      "category": "运动",
      "start_time": "2026-02-28T07:00:00+08:00",
      "duration_minutes": 30
    }
  }'
```

## Docker部署

**构建镜像**:
```bash
docker-compose build
```

**启动服务**:
```bash
docker-compose up -d
```

**查看日志**:
```bash
docker-compose logs -f api
```

**停止服务**:
```bash
docker-compose down
```

## 项目结构

```
LifeAssistantAgent_v2/
├── backend/                 # 后端代码
│   ├── agents/             # 智能体实现
│   │   ├── react_agent.py  # ReAct推理引擎
│   │   └── coordinator.py  # 协调器智能体
│   ├── api/                # API路由
│   │   ├── plan.py         # 日程规划
│   │   ├── react.py        # ReAct推理
│   │   ├── auth.py         # 认证
│   │   ├── events.py       # 事件CRUD
│   │   ├── functions.py    # 函数调用
│   │   └── mcp.py          # MCP集成
│   ├── models/             # 数据模型
│   │   ├── user.py         # 用户模型
│   │   └── event.py        # 事件模型
│   ├── services/           # 业务逻辑
│   │   ├── conflict_resolver.py  # 冲突解决
│   │   ├── notification.py       # 通知服务
│   │   └── mcp_client.py         # MCP客户端
│   └── main.py             # 应用入口
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── App.jsx         # 主应用组件
│   │   └── main.jsx        # 入口文件
│   └── package.json
├── tests/                  # 测试代码
│   ├── unit/               # 单元测试
│   ├── integration/        # 集成测试
│   └── evaluation/         # 评测框架
│       ├── metrics.py      # 评测指标
│       ├── test_data.py    # 测试数据
│       └── run_benchmarks.py  # 运行器
├── docs/                   # 文档
│   ├── ARCHITECTURE.md     # 架构文档
│   └── EVALUATION.md       # 评测文档
├── requirements.txt        # Python依赖
├── docker-compose.yml      # Docker配置
├── Dockerfile              # Docker镜像
└── README.md               # 项目说明
```

## 常见问题

### Q: 如何添加新的子智能体？

A: 在 `backend/agents/` 目录下创建新的智能体类，然后在 `coordinator.py` 中注册：

```python
class MyCustomAgent:
    async def process(self, task: str) -> Dict[str, Any]:
        # 实现处理逻辑
        return {"agent": "custom", "events": []}

# 在 CoordinatorAgent.__init__ 中注册
self.sub_agents["custom"] = MyCustomAgent()
```

### Q: 如何添加新的MCP工具？

A: 在 `backend/api/mcp.py` 的 `MOCK_MCP_TOOLS` 字典中添加工具定义：

```python
MOCK_MCP_TOOLS["my_tool"] = {
    "name": "my_tool",
    "description": "工具描述",
    "input_schema": {
        "type": "object",
        "properties": {
            "param": {"type": "string"}
        }
    },
    "provider": "my_provider"
}
```

### Q: 如何自定义冲突解决策略？

A: 在 `backend/services/conflict_resolver.py` 中添加新策略：

```python
class ConflictResolutionStrategy(Enum):
    MY_STRATEGY = "my_strategy"

# 在 ConflictResolver 中实现策略逻辑
```

### Q: 如何配置通知服务？

A: 在 `.env` 文件中配置相应的API密钥：

```env
SENDGRID_API_KEY=your_sendgrid_key
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
```

## 开发指南

### 代码规范

- 使用 `black` 格式化代码
- 使用 `flake8` 检查代码质量
- 使用 `mypy` 进行类型检查

```bash
# 格式化代码
black backend/

# 检查代码
flake8 backend/

# 类型检查
mypy backend/
```

### 提交规范

使用语义化提交信息：

- `feat:` 新功能
- `fix:` 修复bug
- `docs:` 文档更新
- `test:` 测试相关
- `refactor:` 重构代码
- `style:` 代码格式
- `chore:` 构建/工具相关

示例：
```
feat: add ReAct reasoning visualization
fix: resolve time conflict detection bug
docs: update API documentation
```

### 测试覆盖率

目标：≥ 80%

```bash
pytest tests/ --cov=backend --cov-report=html
```

查看报告：`htmlcov/index.html`

## 性能优化建议

1. **数据库优化**
   - 使用索引加速查询
   - 启用连接池
   - 批量操作减少往返

2. **缓存策略**
   - Redis缓存用户会话
   - LLM响应缓存
   - 静态资源CDN

3. **异步处理**
   - 使用Celery处理后台任务
   - 异步I/O操作
   - 并发请求处理

## 监控和日志

**查看日志**:
```bash
tail -f logs/app.log
```

**监控指标**:
- 访问 http://localhost:8000/metrics (Prometheus格式)
- 使用Grafana可视化

## 贡献指南

欢迎贡献！请遵循以下步骤：

1. Fork项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

## 许可证

MIT License

## 联系方式

- 项目地址: [GitHub](https://github.com/yourusername/LifeAssistantAgent_v2)
- 问题反馈: [Issues](https://github.com/yourusername/LifeAssistantAgent_v2/issues)

## 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化Web框架
- [React](https://react.dev/) - 前端框架
- [Tailwind CSS](https://tailwindcss.com/) - CSS框架
- [DeepSeek](https://www.deepseek.com/) - LLM服务提供商

---

**开始使用 LifeAssistantAgent v2.0，让AI助手管理您的生活！** 🚀
