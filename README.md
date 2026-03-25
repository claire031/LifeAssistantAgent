# LifeAssistantAgent v2.0

## 项目概述

LifeAssistantAgent v2.0 是一个基于多智能体架构的生活管理助手，支持健身、用药、日程管理等功能。本版本在v1基础上进行了全面升级。

## 核心改进

### 1. 显式ReAct推理过程
- 完整的 Thought → Action → Observation 循环
- 实时展示智能体决策过程
- 可追溯的推理链路

### 2. Function Calling API
- 结构化工具定义
- OpenAPI规范兼容
- 支持直接函数调用和智能体模式

### 3. MCP Server集成
- Model Context Protocol支持
- 可扩展的外部工具连接
- 日历同步、天气查询等集成

### 4. 现代化前端界面
- React + Tailwind CSS
- 交互式日历视图
- 实时推理过程可视化
- 响应式设计

### 5. 完整评测框架
- 准确率、冲突解决率等核心指标
- A/B测试支持
- 性能基准测试

### 6. 数据持久化
- SQLite/PostgreSQL支持
- 用户配置文件管理
- 历史记录与偏好学习

### 7. 智能通知系统
- 多渠道通知（浏览器、邮件、短信）
- 跨设备同步
- Webhook集成

## 项目结构

```
LifeAssistantAgent_v2/
├── backend/
│   ├── agents/          # 智能体定义
│   │   ├── coordinator.py
│   │   ├── fitness_trainer.py
│   │   ├── pharmacist.py
│   │   └── react_agent.py
│   ├── api/             # API路由
│   │   ├── plan.py
│   │   ├── remind.py
│   │   └── functions.py
│   ├── models/          # 数据模型
│   │   ├── event.py
│   │   ├── user.py
│   │   └── database.py
│   ├── services/        # 业务逻辑
│   │   ├── conflict_resolver.py
│   │   ├── notification.py
│   │   └── mcp_client.py
│   └── utils/           # 工具函数
│       ├── parser.py
│       └── time_utils.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── App.jsx
│   └── public/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── evaluation/
│       ├── metrics.py
│       └── benchmarks.py
├── docs/
│   ├── API.md
│   ├── ARCHITECTURE.md
│   └── EVALUATION.md
├── requirements.txt
├── .env.example
└── README.md
```

## 快速开始

### 环境配置

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入 DEEPSEEK_API_KEY
```

### 启动后端

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 启动前端

```bash
cd frontend
npm install
npm run dev
```

### 运行测试

```bash
# 单元测试
pytest tests/unit -v

# 集成测试
pytest tests/integration -v

# 评测框架
python tests/evaluation/run_benchmarks.py
```

## API文档

启动服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 评测指标

### 核心指标
- **准确率**: 事件解析正确率
- **冲突解决率**: 时间冲突自动解决成功率
- **响应时间**: API平均响应时间
- **用户满意度**: 基于反馈的评分

### 评测方法
详见 `docs/EVALUATION.md`

## 技术栈

### 后端
- FastAPI
- SQLAlchemy
- Pydantic
- DeepSeek API
- MCP Protocol

### 前端
- React 18
- Tailwind CSS
- Vite
- Axios

### 测试
- pytest
- pytest-asyncio
- httpx (测试客户端)

## 开发路线图

- [x] Phase 1: 项目架构设计
- [ ] Phase 2: 核心功能实现
- [ ] Phase 3: MCP集成
- [ ] Phase 4: 前端开发
- [ ] Phase 5: 评测框架

## 贡献指南

欢迎提交Issue和Pull Request。

## 许可证

MIT License
