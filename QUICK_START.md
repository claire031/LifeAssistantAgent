# 🚀 快速启动指南

## 方式1: 使用自动化脚本（推荐）

### Windows 用户

双击运行 `start.bat`，或在命令行中：

```cmd
start.bat
```

脚本会自动：
1. ✅ 检查 Python 环境
2. ✅ 创建 .env 文件（如果不存在）
3. ✅ 提示你配置 API Key
4. ✅ 创建虚拟环境
5. ✅ 安装依赖
6. ✅ 初始化数据库
7. ✅ 启动后端服务

### Mac/Linux 用户

```bash
chmod +x start.sh
./start.sh
```

## 方式2: 手动配置

### 步骤1: 配置 API Key

```bash
# 1. 复制环境变量模板
copy .env.example .env  # Windows
# 或
cp .env.example .env    # Mac/Linux

# 2. 编辑 .env 文件
notepad .env            # Windows
# 或
nano .env               # Mac/Linux

# 3. 找到这一行并替换
DEEPSEEK_API_KEY=YOUR_API_KEY_HERE
# 改为
DEEPSEEK_API_KEY=sk-你的真实key

# 4. 保存文件
```

### 步骤2: 安装依赖

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
.venv\Scripts\activate  # Windows
# 或
source .venv/bin/activate  # Mac/Linux

# 安装依赖
pip install -r requirements.txt
```

### 步骤3: 初始化数据库

```bash
python -c "from backend.models import init_db; import asyncio; asyncio.run(init_db())"
```

### 步骤4: 启动服务

```bash
# 启动后端
cd backend
uvicorn main:app --reload --port 8000
```

### 步骤5: 启动前端（新终端）

```bash
cd frontend
npm install
npm run dev
```

## 访问应用

- **后端 API 文档**: http://localhost:8000/docs
- **前端界面**: http://localhost:5173
- **健康检查**: http://localhost:8000/health

## 获取 DeepSeek API Key

1. 访问: https://platform.deepseek.com/
2. 注册账号
3. 进入 API Keys 页面
4. 创建新的 API Key
5. 复制 Key（格式: sk-xxxxxxxx）

## 验证配置

运行配置检查脚本：

```bash
python setup_env.py
```

## 常见问题

### Q: 提示 "未找到 Python"
**A**: 安装 Python 3.10+ 并添加到 PATH

### Q: 提示 "API Key 无效"
**A**: 检查 .env 文件中的 API Key 是否正确

### Q: 端口被占用
**A**: 修改端口号：
```bash
uvicorn main:app --reload --port 8001
```

### Q: 依赖安装失败
**A**: 尝试升级 pip：
```bash
pip install --upgrade pip
```

## 下一步

配置完成后，查看：
- `ACTION_CHECKLIST.md` - 了解下一步开发任务
- `DEVELOPER_GUIDE.md` - 学习开发规范
- `docs/API.md` - 查看 API 文档

## 安全提醒

⚠️ **重要**:
- 不要将 API Key 分享给任何人
- 不要将 .env 文件提交到 Git
- 定期更换 API Key
- 监控 API 使用情况和费用

---

**准备就绪！开始你的开发之旅吧！** 🚀
