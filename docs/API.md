# LifeAssistantAgent v2.0 - API文档

## 基础信息

**Base URL**: `http://localhost:8000`

**认证方式**: JWT Bearer Token

**Content-Type**: `application/json`

## 认证 API

### 注册用户

**POST** `/api/auth/register`

创建新用户账户。

**请求体**:
```json
{
  "email": "user@example.com",
  "username": "testuser",
  "password": "securepassword123",
  "full_name": "张三",
  "timezone": "Asia/Shanghai",
  "language": "zh-CN"
}
```

**响应** (201 Created):
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "testuser",
  "full_name": "张三",
  "is_active": true,
  "timezone": "Asia/Shanghai",
  "language": "zh-CN",
  "created_at": "2026-02-27T10:00:00+08:00"
}
```

### 用户登录

**POST** `/api/auth/login`

获取访问令牌。

**请求体**:
```json
{
  "username": "testuser",
  "password": "securepassword123"
}
```

**响应** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 获取当前用户信息

**GET** `/api/auth/me`

**Headers**: `Authorization: Bearer {token}`

**响应** (200 OK):
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "testuser",
  "full_name": "张三",
  "timezone": "Asia/Shanghai",
  "fitness_goal": "减脂"
}
```

## 日程规划 API

### 生成日程计划

**POST** `/api/plan`

根据用户需求生成结构化日程。

**Headers**: `Authorization: Bearer {token}`

**请求体**:
```json
{
  "prompt": "明天早上8点服用维生素C，中午12点去健身房，晚上7点吃减脂晚餐",
  "horizon": "week",
  "start_date": "2026-02-28",
  "max_iterations": 5,
  "use_react": true
}
```

**参数说明**:
- `prompt` (必需): 用户需求描述
- `horizon` (可选): 规划周期 - `day`/`week`/`month`/`quarter`，默认 `week`
- `start_date` (可选): 起始日期，ISO格式
- `max_iterations` (可选): 最大推理迭代次数，默认 5
- `use_react` (可选): 是否使用ReAct推理，默认 true

**响应** (200 OK):
```json
{
  "success": true,
  "events": [
    {
      "id": 1,
      "title": "服用维生素C",
      "category": "用药",
      "start_time": "2026-02-28T08:00:00+08:00",
      "end_time": "2026-02-28T08:05:00+08:00",
      "duration_minutes": 5,
      "details": "每日服用维生素C 1片",
      "reminder_minutes_before": 10,
      "notes": null
    },
    {
      "id": 2,
      "title": "健身房训练",
      "category": "运动",
      "start_time": "2026-02-28T12:00:00+08:00",
      "end_time": "2026-02-28T13:00:00+08:00",
      "duration_minutes": 60,
      "details": "力量训练 + 有氧运动",
      "reminder_minutes_before": 30,
      "notes": null
    }
  ],
  "raw_output": "...",
  "reasoning_history": [
    {
      "step": 1,
      "type": "thought",
      "content": "用户需要安排明天的用药、健身和饮食..."
    }
  ],
  "conflicts_resolved": 0,
  "base_time": "2026-02-27T10:00:00+08:00",
  "timezone": "Asia/Shanghai",
  "plan_horizon": "week",
  "plan_start": "2026-02-28",
  "plan_days": 7
}
```

### 启动提醒任务

**POST** `/api/remind`

为事件启动后台提醒任务。

**Headers**: `Authorization: Bearer {token}`

**请求体**:
```json
{
  "events": [
    {
      "title": "服药",
      "start_time": "2026-02-28T08:00:00+08:00",
      "reminder_minutes_before": 10
    }
  ]
}
```

**响应** (200 OK):
```json
{
  "status": "started",
  "scheduled_reminders": 1
}
```

## 事件管理 API

### 创建事件

**POST** `/api/events/`

**Headers**: `Authorization: Bearer {token}`

**请求体**:
```json
{
  "title": "晨跑",
  "category": "运动",
  "start_time": "2026-02-28T07:00:00+08:00",
  "duration_minutes": 30,
  "details": "公园慢跑5公里",
  "reminder_minutes_before": 15
}
```

**响应** (201 Created):
```json
{
  "id": 1,
  "user_id": 1,
  "title": "晨跑",
  "category": "运动",
  "start_time": "2026-02-28T07:00:00+08:00",
  "end_time": "2026-02-28T07:30:00+08:00",
  "duration_minutes": 30,
  "details": "公园慢跑5公里",
  "reminder_minutes_before": 15,
  "created_at": "2026-02-27T10:00:00+08:00"
}
```

### 获取事件列表

**GET** `/api/events/`

**Headers**: `Authorization: Bearer {token}`

**查询参数**:
- `start_date`: 开始日期过滤
- `end_date`: 结束日期过滤
- `category`: 类别过滤
- `limit`: 返回数量限制 (默认100)
- `offset`: 偏移量 (默认0)

**示例**: `/api/events/?category=运动&limit=10`

**响应** (200 OK):
```json
[
  {
    "id": 1,
    "title": "晨跑",
    "category": "运动",
    "start_time": "2026-02-28T07:00:00+08:00",
    ...
  }
]
```

### 获取单个事件

**GET** `/api/events/{event_id}`

**Headers**: `Authorization: Bearer {token}`

**响应** (200 OK):
```json
{
  "id": 1,
  "title": "晨跑",
  "category": "运动",
  ...
}
```

### 更新事件

**PUT** `/api/events/{event_id}`

**Headers**: `Authorization: Bearer {token}`

**请求体** (部分更新):
```json
{
  "start_time": "2026-02-28T07:30:00+08:00",
  "duration_minutes": 45
}
```

**响应** (200 OK):
```json
{
  "id": 1,
  "title": "晨跑",
  "start_time": "2026-02-28T07:30:00+08:00",
  "duration_minutes": 45,
  ...
}
```

### 删除事件

**DELETE** `/api/events/{event_id}`

**Headers**: `Authorization: Bearer {token}`

**响应** (204 No Content)

### 获取即将到来的事件

**GET** `/api/events/upcoming/`

**Headers**: `Authorization: Bearer {token}`

**查询参数**:
- `days`: 未来天数 (默认7)

**响应** (200 OK):
```json
[
  {
    "id": 1,
    "title": "晨跑",
    "start_time": "2026-02-28T07:00:00+08:00",
    ...
  }
]
```

### 获取今日事件

**GET** `/api/events/today/`

**Headers**: `Authorization: Bearer {token}`

**响应** (200 OK):
```json
[
  {
    "id": 1,
    "title": "服药",
    "start_time": "2026-02-27T08:00:00+08:00",
    ...
  }
]
```

### 批量创建事件

**POST** `/api/events/batch`

**Headers**: `Authorization: Bearer {token}`

**请求体**:
```json
[
  {
    "title": "早餐",
    "category": "饮食",
    "start_time": "2026-02-28T07:30:00+08:00",
    "duration_minutes": 30
  },
  {
    "title": "午餐",
    "category": "饮食",
    "start_time": "2026-02-28T12:00:00+08:00",
    "duration_minutes": 60
  }
]
```

**响应** (200 OK):
```json
[
  {
    "id": 1,
    "title": "早餐",
    ...
  },
  {
    "id": 2,
    "title": "午餐",
    ...
  }
]
```

## ReAct推理 API

### 运行ReAct推理

**POST** `/api/react/run`

执行显式推理任务。

**Headers**: `Authorization: Bearer {token}`

**请求体**:
```json
{
  "task": "为用户规划明天的健身和饮食计划",
  "context": "用户目标：减脂，当前体重70kg",
  "max_iterations": 10,
  "verbose": true
}
```

**响应** (200 OK):
```json
{
  "success": true,
  "answer": "已为用户生成减脂计划...",
  "reasoning_history": [
    {
      "step": 1,
      "type": "thought",
      "content": "用户目标是减脂，需要制定低热量饮食和有氧运动计划"
    },
    {
      "step": 2,
      "type": "action",
      "content": "Tool: create_event",
      "metadata": {
        "tool": "create_event",
        "arguments": {"title": "有氧运动", "duration_minutes": 45}
      }
    },
    {
      "step": 3,
      "type": "observation",
      "content": "Tool 'create_event' returned: {\"id\": 1, \"title\": \"有氧运动\"}"
    },
    {
      "step": 4,
      "type": "answer",
      "content": "已生成包含3次有氧运动和低热量饮食的减脂计划"
    }
  ],
  "iterations": 4
}
```

## 函数调用 API

### 获取可用函数列表

**GET** `/api/functions/`

**Headers**: `Authorization: Bearer {token}`

**响应** (200 OK):
```json
[
  {
    "name": "create_event",
    "description": "创建新的日程事件",
    "parameters": [
      {
        "name": "title",
        "type": "string",
        "description": "事件标题",
        "required": true
      }
    ],
    "returns": {
      "type": "object",
      "description": "创建的事件对象"
    }
  }
]
```

### 调用函数

**POST** `/api/functions/call`

**Headers**: `Authorization: Bearer {token}`

**请求体**:
```json
{
  "function_name": "create_event",
  "arguments": {
    "title": "晨跑",
    "category": "运动",
    "start_time": "2026-02-28T07:00:00+08:00",
    "duration_minutes": 30
  }
}
```

**响应** (200 OK):
```json
{
  "success": true,
  "result": {
    "id": 1,
    "title": "晨跑",
    "user_id": 1,
    "created_at": "2026-02-27T10:00:00+08:00"
  }
}
```

### 获取OpenAPI Schema

**GET** `/api/functions/schema/openapi`

**Headers**: `Authorization: Bearer {token}`

**响应** (200 OK):
```json
{
  "functions": [
    {
      "name": "create_event",
      "description": "创建新的日程事件",
      "parameters": {
        "type": "object",
        "properties": {
          "title": {
            "type": "string",
            "description": "事件标题"
          }
        },
        "required": ["title"]
      }
    }
  ]
}
```

## MCP集成 API

### 获取MCP工具列表

**GET** `/api/mcp/tools`

**Headers**: `Authorization: Bearer {token}`

**响应** (200 OK):
```json
[
  {
    "name": "get_weather",
    "description": "获取指定地点的天气信息",
    "input_schema": {
      "type": "object",
      "properties": {
        "location": {"type": "string"}
      }
    },
    "provider": "weather_api"
  }
]
```

### 调用MCP工具

**POST** `/api/mcp/invoke`

**Headers**: `Authorization: Bearer {token}`

**请求体**:
```json
{
  "tool_name": "get_weather",
  "arguments": {
    "location": "Beijing"
  }
}
```

**响应** (200 OK):
```json
{
  "success": true,
  "result": {
    "location": "Beijing",
    "temperature": 22,
    "condition": "晴朗",
    "humidity": 45,
    "forecast": "今天天气晴朗，适合户外运动"
  },
  "metadata": {
    "tool": "get_weather",
    "provider": "weather_api"
  }
}
```

### 获取MCP提供商列表

**GET** `/api/mcp/providers`

**Headers**: `Authorization: Bearer {token}`

**响应** (200 OK):
```json
{
  "providers": [
    {
      "name": "weather_api",
      "status": "connected",
      "tools": ["get_weather"]
    },
    {
      "name": "google_calendar",
      "status": "connected",
      "tools": ["get_calendar_events"]
    }
  ]
}
```

## 系统 API

### 健康检查

**GET** `/health`

**响应** (200 OK):
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "environment": "development"
}
```

## 错误响应

所有API在出错时返回统一格式：

**响应** (4xx/5xx):
```json
{
  "detail": "错误描述信息"
}
```

**常见错误码**:
- `400 Bad Request`: 请求参数错误
- `401 Unauthorized`: 未认证或token无效
- `403 Forbidden`: 无权限访问
- `404 Not Found`: 资源不存在
- `422 Unprocessable Entity`: 数据验证失败
- `500 Internal Server Error`: 服务器内部错误

## 速率限制

- 未认证请求: 100 requests/hour
- 已认证请求: 1000 requests/hour

超出限制返回 `429 Too Many Requests`

## 分页

支持分页的端点使用以下参数：
- `limit`: 每页数量 (默认100, 最大1000)
- `offset`: 偏移量 (默认0)

响应头包含分页信息：
```
X-Total-Count: 150
X-Page-Size: 100
X-Page-Offset: 0
```

## WebSocket (计划中)

实时推理过程推送：

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/react');

ws.onmessage = (event) => {
  const step = JSON.parse(event.data);
  console.log('Reasoning step:', step);
};
```

---

**完整API文档**: http://localhost:8000/docs (Swagger UI)
**ReDoc文档**: http://localhost:8000/redoc
