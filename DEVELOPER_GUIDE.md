# LifeAssistantAgent v2.0 - 开发者指南

## 目录

1. [开发环境设置](#开发环境设置)
2. [代码规范](#代码规范)
3. [Git工作流](#git工作流)
4. [测试指南](#测试指南)
5. [调试技巧](#调试技巧)
6. [性能优化](#性能优化)
7. [常见问题](#常见问题)
8. [贡献指南](#贡献指南)

---

## 开发环境设置

### 1. 必需工具

**Python环境**:
```bash
# 检查Python版本
python --version  # 需要 3.10+

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows
.venv\Scripts\activate
# Unix/Mac
source .venv/bin/activate

# 升级pip
pip install --upgrade pip
```

**Node.js环境**:
```bash
# 检查Node版本
node --version  # 需要 18+
npm --version

# 安装pnpm (可选，更快)
npm install -g pnpm
```

**数据库工具**:
```bash
# SQLite (开发环境)
sqlite3 --version

# PostgreSQL (生产环境)
psql --version
```

**开发工具**:
```bash
# Git
git --version

# Docker
docker --version
docker-compose --version
```

### 2. IDE配置

**VS Code推荐插件**:
```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "ms-python.black-formatter",
    "ms-python.flake8",
    "dbaeumer.vscode-eslint",
    "esbenp.prettier-vscode",
    "bradlc.vscode-tailwindcss",
    "dsznajder.es7-react-js-snippets"
  ]
}
```

**VS Code设置** (`.vscode/settings.json`):
```json
{
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "python.formatting.blackArgs": ["--line-length", "100"],
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true
  },
  "[python]": {
    "editor.defaultFormatter": "ms-python.black-formatter"
  },
  "[javascript]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[javascriptreact]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  }
}
```

### 3. 环境变量配置

**开发环境** (`.env.development`):
```env
# API配置
DEEPSEEK_API_KEY=sk-test-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat

# 数据库
DATABASE_URL=sqlite+aiosqlite:///./dev.db

# 认证
SECRET_KEY=dev-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=60

# 调试
DEBUG=true
LOG_LEVEL=DEBUG

# CORS
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173

# 通知服务 (可选)
SENDGRID_API_KEY=
TWILIO_ACCOUNT_SID=
```

**测试环境** (`.env.test`):
```env
DATABASE_URL=sqlite+aiosqlite:///./test.db
SECRET_KEY=test-secret-key
DEBUG=true
LOG_LEVEL=INFO
```

**生产环境** (`.env.production`):
```env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/lifeassistant
SECRET_KEY=<strong-random-key>
DEBUG=false
LOG_LEVEL=WARNING
ALLOWED_ORIGINS=https://yourdomain.com
```

---

## 代码规范

### Python代码规范

**遵循PEP 8**:
```python
# 好的示例
class EventService:
    """事件服务类"""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def create_event(
        self,
        user_id: int,
        event_data: EventCreate
    ) -> EventResponse:
        """
        创建新事件

        Args:
            user_id: 用户ID
            event_data: 事件数据

        Returns:
            创建的事件对象
        """
        db_event = EventDB(user_id=user_id, **event_data.model_dump())
        self.db.add(db_event)
        await self.db.commit()
        return db_event
```

**类型注解**:
```python
from typing import List, Optional, Dict, Any

# 始终使用类型注解
def process_events(
    events: List[EventResponse],
    user_preferences: Optional[Dict[str, Any]] = None
) -> List[EventResponse]:
    """处理事件列表"""
    pass
```

**异步函数**:
```python
# 使用async/await
async def fetch_user_data(user_id: int) -> UserResponse:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"/users/{user_id}")
        return UserResponse(**response.json())
```

**错误处理**:
```python
from fastapi import HTTPException, status

# 明确的错误处理
async def get_event(event_id: int) -> EventResponse:
    event = await db.get(EventDB, event_id)

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event {event_id} not found"
        )

    return event
```

### JavaScript/React代码规范

**组件结构**:
```jsx
import React, { useState, useEffect } from 'react';
import PropTypes from 'prop-types';

/**
 * 事件卡片组件
 */
const EventCard = ({ event, onEdit, onDelete }) => {
  const [isEditing, setIsEditing] = useState(false);

  useEffect(() => {
    // 副作用逻辑
  }, [event]);

  const handleEdit = () => {
    setIsEditing(true);
    onEdit(event);
  };

  return (
    <div className="event-card">
      <h3>{event.title}</h3>
      <p>{event.details}</p>
      <button onClick={handleEdit}>编辑</button>
    </div>
  );
};

EventCard.propTypes = {
  event: PropTypes.object.isRequired,
  onEdit: PropTypes.func.isRequired,
  onDelete: PropTypes.func.isRequired,
};

export default EventCard;
```

**Hooks使用**:
```jsx
// 自定义Hook
const useEvents = (userId) => {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchEvents = async () => {
      setLoading(true);
      try {
        const response = await api.get(`/events?user_id=${userId}`);
        setEvents(response.data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchEvents();
  }, [userId]);

  return { events, loading, error };
};
```

### 命名规范

**Python**:
- 类名: `PascalCase` (例: `EventService`, `ReActAgent`)
- 函数/变量: `snake_case` (例: `create_event`, `user_id`)
- 常量: `UPPER_SNAKE_CASE` (例: `MAX_ITERATIONS`, `API_KEY`)
- 私有方法: `_leading_underscore` (例: `_parse_response`)

**JavaScript/React**:
- 组件: `PascalCase` (例: `EventCard`, `ReasoningView`)
- 函数/变量: `camelCase` (例: `handleClick`, `userId`)
- 常量: `UPPER_SNAKE_CASE` (例: `API_BASE_URL`)
- 文件名: `kebab-case` (例: `event-card.jsx`, `api-client.js`)

---

## Git工作流

### 分支策略

```
main (生产)
  ├── develop (开发)
  │   ├── feature/react-reasoning (功能分支)
  │   ├── feature/mcp-integration
  │   └── feature/frontend-calendar
  ├── hotfix/critical-bug (紧急修复)
  └── release/v2.1.0 (发布分支)
```

### 提交规范

**格式**: `<type>(<scope>): <subject>`

**类型**:
- `feat`: 新功能
- `fix`: Bug修复
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 重构
- `test`: 测试相关
- `chore`: 构建/工具相关
- `perf`: 性能优化

**示例**:
```bash
git commit -m "feat(react): add explicit reasoning visualization"
git commit -m "fix(conflict): resolve priority calculation bug"
git commit -m "docs(api): update authentication endpoints"
git commit -m "test(agent): add unit tests for coordinator"
git commit -m "refactor(services): extract notification logic"
```

### 工作流程

**1. 创建功能分支**:
```bash
git checkout develop
git pull origin develop
git checkout -b feature/my-feature
```

**2. 开发并提交**:
```bash
# 频繁提交
git add .
git commit -m "feat(scope): add feature X"

# 推送到远程
git push origin feature/my-feature
```

**3. 创建Pull Request**:
```markdown
## 功能描述
添加ReAct推理可视化功能

## 变更内容
- 实现ReActStep组件
- 添加推理历史展示
- 更新API响应格式

## 测试
- [x] 单元测试通过
- [x] 集成测试通过
- [x] 手动测试完成

## 截图
[添加截图]

## 相关Issue
Closes #123
```

**4. 代码审查**:
- 至少1人审查
- 所有测试通过
- 无冲突

**5. 合并到develop**:
```bash
git checkout develop
git merge --no-ff feature/my-feature
git push origin develop
```

---

## 测试指南

### 单元测试

**测试文件结构**:
```
tests/
├── unit/
│   ├── test_react_agent.py
│   ├── test_conflict_resolver.py
│   ├── test_coordinator.py
│   └── test_models.py
├── integration/
│   ├── test_api_plan.py
│   ├── test_api_events.py
│   └── test_auth_flow.py
└── evaluation/
    ├── metrics.py
    └── run_benchmarks.py
```

**编写测试**:
```python
import pytest
from backend.services.conflict_resolver import ConflictResolver

@pytest.fixture
def sample_events():
    """测试数据fixture"""
    return [
        EventResponse(id=1, title="服药", category="用药", ...),
        EventResponse(id=2, title="跑步", category="运动", ...)
    ]

@pytest.mark.asyncio
async def test_conflict_detection(sample_events):
    """测试冲突检测"""
    resolver = ConflictResolver()
    conflicts = resolver.detect_conflicts(sample_events)

    assert len(conflicts) == 1
    assert conflicts[0].event_a.category == "用药"

def test_priority_calculation():
    """测试优先级计算"""
    from backend.models.event import get_event_priority

    assert get_event_priority("用药") == 3
    assert get_event_priority("运动") == 2
    assert get_event_priority("饮食") == 1
```

**运行测试**:
```bash
# 运行所有测试
pytest

# 运行特定文件
pytest tests/unit/test_react_agent.py

# 运行特定测试
pytest tests/unit/test_react_agent.py::test_agent_initialization

# 显示详细输出
pytest -v

# 显示print输出
pytest -s

# 生成覆盖率报告
pytest --cov=backend --cov-report=html

# 并行运行
pytest -n auto
```

### 集成测试

```python
import pytest
from httpx import AsyncClient
from backend.main import app

@pytest.mark.asyncio
async def test_plan_endpoint():
    """测试日程规划端点"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # 登录获取token
        login_response = await client.post("/api/auth/login", json={
            "username": "testuser",
            "password": "testpass"
        })
        token = login_response.json()["access_token"]

        # 调用规划API
        response = await client.post(
            "/api/plan",
            json={"prompt": "明天早上8点吃药"},
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["events"]) > 0
```

### 端到端测试

```python
@pytest.mark.e2e
async def test_complete_user_journey():
    """测试完整用户流程"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # 1. 注册
        register_response = await client.post("/api/auth/register", json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123"
        })
        assert register_response.status_code == 201

        # 2. 登录
        login_response = await client.post("/api/auth/login", json={
            "username": "testuser",
            "password": "testpass123"
        })
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. 生成计划
        plan_response = await client.post(
            "/api/plan",
            json={"prompt": "明天的健身计划"},
            headers=headers
        )
        assert plan_response.status_code == 200
        events = plan_response.json()["events"]

        # 4. 获取事件列表
        events_response = await client.get("/api/events/", headers=headers)
        assert events_response.status_code == 200

        # 5. 更新事件
        event_id = events[0]["id"]
        update_response = await client.put(
            f"/api/events/{event_id}",
            json={"title": "更新后的标题"},
            headers=headers
        )
        assert update_response.status_code == 200

        # 6. 删除事件
        delete_response = await client.delete(
            f"/api/events/{event_id}",
            headers=headers
        )
        assert delete_response.status_code == 204
```

---

## 调试技巧

### 后端调试

**使用loguru**:
```python
from loguru import logger

# 添加调试日志
logger.debug("Processing event: {}", event.title)
logger.info("User {} created event {}", user_id, event_id)
logger.warning("Conflict detected between events")
logger.error("Failed to save event: {}", error)

# 带上下文的日志
with logger.contextualize(user_id=user.id):
    logger.info("Processing request")
```

**使用pdb调试器**:
```python
import pdb

async def process_event(event):
    # 设置断点
    pdb.set_trace()

    # 或使用breakpoint() (Python 3.7+)
    breakpoint()

    result = await some_async_function()
    return result
```

**VS Code调试配置** (`.vscode/launch.json`):
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "backend.main:app",
        "--reload",
        "--port",
        "8000"
      ],
      "jinja": true,
      "justMyCode": false
    },
    {
      "name": "Python: Pytest",
      "type": "python",
      "request": "launch",
      "module": "pytest",
      "args": [
        "tests/",
        "-v"
      ]
    }
  ]
}
```

### 前端调试

**React DevTools**:
```jsx
// 使用React DevTools浏览器扩展
// 检查组件状态和props

// 添加调试信息
useEffect(() => {
  console.log('Component mounted');
  console.log('Current state:', state);
}, [state]);
```

**网络请求调试**:
```javascript
// 使用axios拦截器
axios.interceptors.request.use(request => {
  console.log('Starting Request', request);
  return request;
});

axios.interceptors.response.use(response => {
  console.log('Response:', response);
  return response;
});
```

---

## 性能优化

### 后端优化

**1. 数据库查询优化**:
```python
# 使用select_in_load避免N+1问题
from sqlalchemy.orm import selectinload

query = select(UserDB).options(
    selectinload(UserDB.events)
).where(UserDB.id == user_id)

# 使用索引
class EventDB(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    start_time = Column(DateTime, index=True)  # 添加索引
```

**2. 缓存策略**:
```python
from functools import lru_cache
import redis

# 内存缓存
@lru_cache(maxsize=128)
def get_user_preferences(user_id: int):
    return db.query(UserPreferences).filter_by(user_id=user_id).first()

# Redis缓存
redis_client = redis.Redis(host='localhost', port=6379)

async def get_cached_events(user_id: int):
    cache_key = f"events:{user_id}"
    cached = redis_client.get(cache_key)

    if cached:
        return json.loads(cached)

    events = await db.query(EventDB).filter_by(user_id=user_id).all()
    redis_client.setex(cache_key, 3600, json.dumps(events))
    return events
```

**3. 异步批处理**:
```python
import asyncio

# 并发处理多个任务
async def process_multiple_events(events):
    tasks = [process_single_event(event) for event in events]
    results = await asyncio.gather(*tasks)
    return results
```

### 前端优化

**1. 组件懒加载**:
```jsx
import React, { lazy, Suspense } from 'react';

const Calendar = lazy(() => import('./components/Calendar'));

function App() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <Calendar />
    </Suspense>
  );
}
```

**2. 使用useMemo和useCallback**:
```jsx
const EventList = ({ events, onEventClick }) => {
  // 缓存计算结果
  const sortedEvents = useMemo(() => {
    return events.sort((a, b) =>
      new Date(a.start_time) - new Date(b.start_time)
    );
  }, [events]);

  // 缓存回调函数
  const handleClick = useCallback((event) => {
    onEventClick(event);
  }, [onEventClick]);

  return (
    <div>
      {sortedEvents.map(event => (
        <EventCard key={event.id} event={event} onClick={handleClick} />
      ))}
    </div>
  );
};
```

**3. 虚拟滚动**:
```jsx
import { FixedSizeList } from 'react-window';

const EventList = ({ events }) => {
  const Row = ({ index, style }) => (
    <div style={style}>
      <EventCard event={events[index]} />
    </div>
  );

  return (
    <FixedSizeList
      height={600}
      itemCount={events.length}
      itemSize={100}
      width="100%"
    >
      {Row}
    </FixedSizeList>
  );
};
```

---

## 常见问题

### Q1: 数据库迁移失败

**问题**: Alembic迁移报错

**解决**:
```bash
# 检查当前版本
alembic current

# 回滚到上一个版本
alembic downgrade -1

# 重新迁移
alembic upgrade head

# 如果仍然失败，删除数据库重新创建
rm lifeassistant.db
python -c "from backend.models import init_db; import asyncio; asyncio.run(init_db())"
```

### Q2: CORS错误

**问题**: 前端请求被CORS阻止

**解决**:
```python
# backend/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # 添加前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Q3: JWT token过期

**问题**: 401 Unauthorized错误

**解决**:
```javascript
// 前端自动刷新token
axios.interceptors.response.use(
  response => response,
  async error => {
    if (error.response.status === 401) {
      // 刷新token
      const refreshResponse = await axios.post('/api/auth/refresh');
      const newToken = refreshResponse.data.access_token;

      // 保存新token
      localStorage.setItem('token', newToken);

      // 重试原请求
      error.config.headers.Authorization = `Bearer ${newToken}`;
      return axios(error.config);
    }
    return Promise.reject(error);
  }
);
```

### Q4: 异步测试失败

**问题**: `RuntimeError: Event loop is closed`

**解决**:
```python
# conftest.py
import pytest
import asyncio

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
```

---

## 贡献指南

### 提交代码前检查清单

- [ ] 代码符合规范（black + flake8）
- [ ] 添加了必要的类型注解
- [ ] 编写了单元测试
- [ ] 测试全部通过
- [ ] 更新了相关文档
- [ ] 提交信息符合规范
- [ ] 无合并冲突

### 代码审查标准

**审查者应检查**:
1. 代码逻辑正确性
2. 性能影响
3. 安全性问题
4. 测试覆盖率
5. 文档完整性
6. 代码可读性

**审查评论示例**:
```markdown
## 建议
- 建议使用`async with`管理数据库会话
- 可以添加缓存提升性能

## 必须修改
- 缺少错误处理
- 需要添加单元测试

## 优点
- 代码结构清晰
- 类型注解完整
```

---

**Happy Coding! 🚀**

如有问题，请查阅文档或提交Issue。
