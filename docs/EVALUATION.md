# LifeAssistantAgent v2.0 - 评测框架文档

## 概述

本文档定义了LifeAssistantAgent v2.0的完整评测框架，包括评测指标、方法论、基准测试和持续改进策略。

## 评测维度

### 1. 功能准确性 (Functional Accuracy)

#### 1.1 事件解析准确率
**定义**: 从用户输入正确提取事件信息的比例

**计算公式**:
```
解析准确率 = (正确解析的事件数 / 总事件数) × 100%
```

**评测方法**:
- 准备标准测试集（100+条用户输入）
- 人工标注ground truth
- 对比系统输出与标注结果
- 计算字段级准确率：title, category, time, details

**通过标准**: ≥ 90%

**测试用例示例**:
```python
{
    "input": "明天早上8点服用降压药，中午12点去健身房",
    "expected": [
        {
            "title": "服用降压药",
            "category": "用药",
            "start_time": "2026-02-28T08:00:00+08:00",
            "duration_minutes": 5
        },
        {
            "title": "健身房训练",
            "category": "运动",
            "start_time": "2026-02-28T12:00:00+08:00",
            "duration_minutes": 60
        }
    ]
}
```

#### 1.2 时间冲突解决率
**定义**: 成功解决时间冲突的比例

**计算公式**:
```
冲突解决率 = (成功解决的冲突数 / 总冲突数) × 100%
```

**评测维度**:
- 冲突检测准确率（是否正确识别所有冲突）
- 解决方案合理性（优先级是否正确应用）
- 最小化调整原则（是否最小化对原计划的影响）

**通过标准**: ≥ 95%

#### 1.3 多智能体协作准确率
**定义**: 子智能体正确处理任务的比例

**评测指标**:
- 任务路由准确率：是否分配给正确的子智能体
- 子智能体输出质量：输出是否符合专业标准
- 协调整合准确率：总协调智能体是否正确整合子智能体输出

**通过标准**: ≥ 85%

### 2. 性能指标 (Performance Metrics)

#### 2.1 响应时间
**定义**: 从用户提交到返回结果的时间

**测量指标**:
- P50延迟: ≤ 2秒
- P95延迟: ≤ 5秒
- P99延迟: ≤ 10秒

**测试方法**:
```python
import time
import statistics

latencies = []
for _ in range(100):
    start = time.time()
    response = await client.post("/api/plan", json=request)
    latency = time.time() - start
    latencies.append(latency)

print(f"P50: {statistics.median(latencies):.2f}s")
print(f"P95: {statistics.quantiles(latencies, n=20)[18]:.2f}s")
print(f"P99: {statistics.quantiles(latencies, n=100)[98]:.2f}s")
```

#### 2.2 吞吐量
**定义**: 系统每秒可处理的请求数

**目标**: ≥ 10 requests/second

**测试方法**: 使用locust或ab进行压力测试

#### 2.3 资源使用
**监控指标**:
- CPU使用率: ≤ 70%
- 内存使用: ≤ 2GB
- 数据库连接数: ≤ 50

### 3. 用户体验 (User Experience)

#### 3.1 用户满意度评分
**收集方式**:
- 每次交互后的5星评分
- 定期用户调研问卷
- NPS (Net Promoter Score)

**目标**: 平均评分 ≥ 4.2/5.0

#### 3.2 任务完成率
**定义**: 用户成功完成目标任务的比例

**计算公式**:
```
任务完成率 = (成功完成的任务数 / 总任务数) × 100%
```

**目标**: ≥ 90%

#### 3.3 错误恢复能力
**评测指标**:
- 错误提示清晰度
- 用户重试成功率
- 平均恢复时间

### 4. 推理质量 (Reasoning Quality)

#### 4.1 ReAct推理步骤合理性
**评测维度**:
- 思考步骤逻辑性（1-5分）
- 工具选择准确性（是否选择最合适的工具）
- 推理链完整性（是否有跳跃或遗漏）

**评测方法**: 人工评审 + 自动化规则检查

#### 4.2 推理效率
**定义**: 达到正确答案所需的平均步骤数

**目标**: 平均 ≤ 5步

#### 4.3 错误处理能力
**评测场景**:
- 工具调用失败时的恢复
- 信息不足时的追问
- 歧义情况的澄清

### 5. 鲁棒性 (Robustness)

#### 5.1 边界情况处理
**测试场景**:
- 空输入
- 超长输入（>1000字符）
- 特殊字符和emoji
- 多语言混合输入
- 时区边界情况

#### 5.2 异常输入容错
**测试用例**:
- 模糊时间表达："大概下午"
- 冲突指令："明天和后天都是周一"
- 不合理需求："每天睡觉24小时"

**目标**: 100%不崩溃，≥80%给出合理提示

#### 5.3 并发处理能力
**测试方法**: 模拟多用户同时请求

**目标**:
- 100并发用户无错误
- 响应时间增长 ≤ 2倍

## 评测流程

### 阶段1: 单元测试
```bash
pytest tests/unit -v --cov=backend --cov-report=html
```

**覆盖率要求**: ≥ 80%

### 阶段2: 集成测试
```bash
pytest tests/integration -v
```

**测试场景**:
- API端到端流程
- 数据库操作
- 多智能体协作
- 冲突解决流程

### 阶段3: 基准测试
```bash
python tests/evaluation/run_benchmarks.py
```

**输出报告**:
- 性能指标汇总
- 准确率分析
- 对比历史版本

### 阶段4: 用户验收测试 (UAT)
- 邀请10-20名真实用户
- 完成预定义任务列表
- 收集反馈和满意度评分

## 评测数据集

### 标准测试集
**规模**: 200条标注样本

**分布**:
- 简单场景（单一事件）: 30%
- 中等复杂度（2-3个事件）: 40%
- 复杂场景（4+事件，含冲突）: 30%

**类别分布**:
- 用药: 25%
- 运动: 25%
- 饮食: 25%
- 其他: 25%

### 压力测试集
**规模**: 1000条自动生成样本

**特点**:
- 随机组合
- 边界情况覆盖
- 异常输入包含

## 持续评测

### 自动化评测流程
```yaml
# .github/workflows/evaluation.yml
name: Continuous Evaluation

on:
  push:
    branches: [main, develop]
  schedule:
    - cron: '0 0 * * *'  # Daily

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run benchmarks
        run: python tests/evaluation/run_benchmarks.py
      - name: Upload results
        uses: actions/upload-artifact@v2
        with:
          name: evaluation-report
          path: tests/evaluation/reports/
```

### 监控指标
**实时监控**:
- API响应时间（Prometheus + Grafana）
- 错误率
- 用户活跃度

**每日报告**:
- 新增用户数
- 任务完成率
- 平均满意度评分

## 改进迭代

### A/B测试框架
**实验设计**:
```python
# 示例：测试新的冲突解决策略
experiment = ABTest(
    name="conflict_resolution_v2",
    control_group="priority_based",
    treatment_group="flexibility_based",
    metric="user_satisfaction",
    sample_size=1000
)
```

**决策标准**:
- 统计显著性: p < 0.05
- 实际改进: ≥ 5%

### 反馈循环
1. 收集用户反馈和错误日志
2. 分析失败案例
3. 更新测试集
4. 改进模型/算法
5. 重新评测
6. 部署上线

## 评测报告模板

```markdown
# LifeAssistantAgent 评测报告

**版本**: v2.0.1
**日期**: 2026-02-27
**评测人**: [姓名]

## 执行摘要
- 总体评分: 4.3/5.0
- 通过率: 92%
- 关键发现: [简述]

## 详细指标

### 功能准确性
| 指标 | 目标 | 实际 | 状态 |
|------|------|------|------|
| 事件解析准确率 | ≥90% | 93.5% | ✅ |
| 冲突解决率 | ≥95% | 96.2% | ✅ |
| 多智能体协作 | ≥85% | 88.1% | ✅ |

### 性能指标
| 指标 | 目标 | 实际 | 状态 |
|------|------|------|------|
| P50延迟 | ≤2s | 1.8s | ✅ |
| P95延迟 | ≤5s | 4.2s | ✅ |
| 吞吐量 | ≥10 req/s | 12.5 req/s | ✅ |

## 失败案例分析
[详细分析3-5个典型失败案例]

## 改进建议
1. [建议1]
2. [建议2]
3. [建议3]

## 下一步行动
- [ ] 修复issue #123
- [ ] 优化冲突解决算法
- [ ] 增加边界情况测试
```

## 工具和脚本

### 评测脚本示例
```python
# tests/evaluation/accuracy_test.py
import json
from pathlib import Path

def evaluate_parsing_accuracy(test_file: str):
    """评测事件解析准确率"""
    with open(test_file) as f:
        test_cases = json.load(f)

    correct = 0
    total = len(test_cases)

    for case in test_cases:
        result = parse_schedule(case['input'])
        if compare_events(result, case['expected']):
            correct += 1

    accuracy = correct / total * 100
    print(f"解析准确率: {accuracy:.2f}%")
    return accuracy
```

## 参考资料

- [ReAct论文](https://arxiv.org/abs/2210.03629)
- [LLM评测最佳实践](https://arxiv.org/abs/2307.03109)
- [多智能体系统评测](https://arxiv.org/abs/2308.04026)
