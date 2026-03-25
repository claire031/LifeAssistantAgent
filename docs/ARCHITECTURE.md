# LifeAssistantAgent v2.0 - 架构文档

## 系统架构概览

LifeAssistantAgent v2.0 采用现代化的微服务架构，支持多智能体协作、显式推理、函数调用和外部工具集成。

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend Layer                        │
│  React + Tailwind CSS + Real-time ReAct Visualization       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                         API Gateway                          │
│              FastAPI + Authentication + CORS                 │
└─────────────────────────────────────────────────────────────┘
                              │
                ┌─────────────┼─────────────┐
                ▼             ▼             ▼
┌──────────────────┐ ┌──────────────┐ ┌──────────────┐
│  Agent Service   │ │ Plan Service │ │ User Service │
│  - ReAct Agent   │ │ - Scheduler  │ │ - Auth       │
│  - Coordinator   │ │ - Conflict   │ │ - Profile    │
│  - Sub-agents    │ │   Resolver   │ │              │
└──────────────────┘ └──────────────┘ └──────────────┘
        │                    │                │
        └────────────────────┼────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                      Data Layer                              │
│  SQLAlchemy + SQLite/PostgreSQL + Redis Cache               │
└─────────────────────────────────────────────────────────────┘
                             │
                ┌────────────┼────────────┐
                ▼            ▼            ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ LLM Provider │  │  MCP Server  │  │ Notification │
│  DeepSeek    │  │  External    │  │   Service    │
│     API      │  │    Tools     │  │ Email/SMS    │
└──────────────┘  └──────────────┘  └──────────────┘
```

## 核心组件

### 1. ReAct Agent (显式推理引擎)

**职责**: 实现 Thought → Action → Observation 循环

**关键特性**:
- 显式推理步骤记录
- 工具调用管理
- 错误恢复机制
- 推理历史追踪

**实现**: `backend/agents/react_agent.py`

```python
class ReActAgent:
    async def run(self, task: str) -> Dict[str, Any]:
        # 1. Generate Thought
        thought = await self._generate_thought(task, context)

        # 2. Select and Execute Action
        action, args = self._parse_action(thought)
        observation = await self._execute_tool(action, args)

        # 3. Update Context with Observation
        context.append(observation)

        # 4. Repeat until task complete
        if self._is_complete(observation):
            return self._extract_answer(observation)
```

### 2. Multi-Agent Coordinator (多智能体协调器)

**职责**: 协调子智能体完成复杂任务

**子智能体**:
- **Fitness Trainer Agent**: 运动和饮食规划
- **Pharmacist Agent**: 用药管理和医疗建议
- **Scheduler Agent**: 日程安排和时间管理

**协调策略**:
```python
class CoordinatorAgent:
    async def route_task(self, task: str) -> Agent:
        # 智能路由到合适的子智能体
        if self._is_fitness_related(task):
            return self.fitness_agent
        elif self._is_medication_related(task):
            return self.pharmacist_agent
        else:
            return self.scheduler_agent

    async def integrate_results(self, results: List[AgentOutput]):
        # 整合多个子智能体的输出
        return self._merge_and_resolve_conflicts(results)
```

### 3. Conflict Resolver (冲突解决引擎)

**职责**: 智能解决时间冲突

**策略**:
- **Priority-based**: 基于类别优先级（用药 > 运动 > 饮食 > 其他）
- **Flexibility-based**: 基于事件灵活性
- **User-preference**: 基于用户历史偏好
- **Negotiation**: 寻找折中方案

**实现**: `backend/services/conflict_resolver.py`

```python
class ConflictResolver:
    def resolve_conflicts(self, events: List[Event]) -> List[Event]:
        conflicts = self.detect_conflicts(events)

        for conflict in conflicts:
            strategy = self._select_strategy(conflict)
            resolved = self._apply_strategy(conflict, strategy)
            events = self._update_events(events, resolved)

        return events
```

### 4. Function Calling API (函数调用接口)

**职责**: 提供结构化的工具/函数定义

**OpenAPI规范兼容**:
```json
{
  "name": "create_event",
  "description": "创建新的日程事件",
  "parameters": {
    "type": "object",
    "properties": {
      "title": {"type": "string", "description": "事件标题"},
      "start_time": {"type": "string", "format": "date-time"},
      "category": {"type": "string", "enum": ["运动", "用药", "饮食", "其他"]}
    },
    "required": ["title", "start_time"]
  }
}
```

**实现**: `backend/api/functions.py`

### 5. MCP Client (Model Context Protocol 客户端)

**职责**: 连接外部工具和服务

**支持的工具**:
- 日历同步 (Google Calendar, Outlook)
- 天气查询
- 地图导航
- 健康数据 (Apple Health, Google Fit)

**实现**: `backend/services/mcp_client.py`

```python
class MCPClient:
    async def call_tool(self, tool_name: str, params: Dict) -> Any:
        # 通过MCP协议调用外部工具
        response = await self.mcp_server.invoke(tool_name, params)
        return response.result
```

### 6. Notification Service (通知服务)

**职责**: 多渠道事件提醒

**支持渠道**:
- 浏览器推送通知
- 邮件 (SendGrid)
- 短信 (Twilio)
- Webhook

**实现**: `backend/services/notification.py`

```python
class NotificationService:
    async def send_reminder(self, event: Event, user: User):
        if user.notification_email:
            await self.email_sender.send(event, user.email)

        if user.notification_sms:
            await self.sms_sender.send(event, user.phone)

        await self.push_notification(event, user.device_tokens)
```

## 数据模型

### User (用户)
```python
class UserDB(Base):
    id: int
    email: str
    username: str
    hashed_password: str

    # Preferences
    timezone: str
    language: str
    notification_email: bool
    notification_sms: bool

    # Health Profile
    age: int
    weight: int
    height: int
    health_conditions: str  # JSON
    allergies: str  # JSON
    fitness_goal: str
```

### Event (事件)
```python
class EventDB(Base):
    id: int
    user_id: int
    title: str
    category: str  # 运动/用药/饮食/其他
    start_time: datetime
    end_time: datetime
    duration_minutes: int
    details: str
    reminder_minutes_before: int
    notes: str
```

## API 端点

### 认证
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `POST /api/auth/refresh` - 刷新token

### 日程管理
- `POST /api/plan` - 生成日程计划
- `GET /api/events` - 获取用户事件列表
- `POST /api/events` - 创建单个事件
- `PUT /api/events/{id}` - 更新事件
- `DELETE /api/events/{id}` - 删除事件

### 推理过程
- `POST /api/react/run` - 运行ReAct推理
- `GET /api/react/history/{session_id}` - 获取推理历史

### 提醒
- `POST /api/remind` - 启动提醒任务
- `GET /api/remind/status` - 查询提醒状态

### 函数调用
- `GET /api/functions` - 获取可用函数列表
- `POST /api/functions/call` - 直接调用函数

### MCP集成
- `GET /api/mcp/tools` - 获取可用MCP工具
- `POST /api/mcp/invoke` - 调用MCP工具

## 安全性

### 认证与授权
- JWT token认证
- 密码哈希 (bcrypt)
- HTTPS强制
- CORS配置

### 数据保护
- 敏感信息加密存储
- SQL注入防护 (SQLAlchemy ORM)
- XSS防护 (输入验证)
- Rate limiting

### API安全
```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def get_current_user(token: str = Depends(security)):
    try:
        payload = jwt.decode(token.credentials, SECRET_KEY)
        user = await get_user_by_username(payload['sub'])
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

## 性能优化

### 缓存策略
- Redis缓存用户会话
- LLM响应缓存（相似查询）
- 数据库查询结果缓存

### 异步处理
- 所有I/O操作使用async/await
- 后台任务队列 (Celery + Redis)
- 批量数据库操作

### 数据库优化
- 索引优化
- 连接池管理
- 查询优化（避免N+1问题）

```python
# 使用连接池
engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True
)
```

## 监控与日志

### 日志系统
```python
from loguru import logger

logger.add(
    "logs/app.log",
    rotation="500 MB",
    retention="10 days",
    level="INFO"
)
```

### 监控指标
- Prometheus metrics
- Grafana dashboards
- 错误追踪 (Sentry)

### 健康检查
```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "database": await check_db_connection(),
        "redis": await check_redis_connection(),
        "llm_api": await check_llm_api()
    }
```

## 部署架构

### 开发环境
```bash
# 本地开发
uvicorn backend.main:app --reload --port 8000
```

### 生产环境
```yaml
# docker-compose.yml
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://...
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
```

## 扩展性

### 水平扩展
- 无状态API设计
- 负载均衡 (Nginx)
- 数据库读写分离

### 插件系统
```python
class PluginManager:
    def register_agent(self, agent: Agent):
        """注册新的子智能体"""
        self.agents[agent.name] = agent

    def register_tool(self, tool: Tool):
        """注册新的工具函数"""
        self.tools[tool.name] = tool
```

## 测试策略

### 单元测试
```python
# tests/unit/test_conflict_resolver.py
@pytest.mark.asyncio
async def test_priority_based_resolution():
    resolver = ConflictResolver(strategy="priority")
    events = [medication_event, exercise_event]
    resolved = resolver.resolve_conflicts(events)
    assert resolved[0].category == "用药"
```

### 集成测试
```python
# tests/integration/test_api.py
@pytest.mark.asyncio
async def test_plan_endpoint():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/plan", json={
            "prompt": "明天早上8点吃药"
        })
        assert response.status_code == 200
        assert len(response.json()["events"]) > 0
```

### 端到端测试
```python
# tests/e2e/test_user_flow.py
async def test_complete_user_journey():
    # 1. 注册
    user = await register_user(...)

    # 2. 登录
    token = await login(user)

    # 3. 创建计划
    plan = await create_plan(token, prompt)

    # 4. 验证结果
    assert plan.events
```

## 未来规划

### Phase 2 (Q2 2026)
- [ ] 语音输入支持
- [ ] 多语言支持 (英文、日文)
- [ ] 移动端App

### Phase 3 (Q3 2026)
- [ ] 智能推荐系统
- [ ] 社交功能（分享计划）
- [ ] 数据分析仪表板

### Phase 4 (Q4 2026)
- [ ] 企业版功能
- [ ] API开放平台
- [ ] 第三方集成市场

## 参考资料

- [FastAPI文档](https://fastapi.tiangolo.com/)
- [SQLAlchemy文档](https://docs.sqlalchemy.org/)
- [ReAct论文](https://arxiv.org/abs/2210.03629)
- [MCP协议规范](https://modelcontextprotocol.io/)
