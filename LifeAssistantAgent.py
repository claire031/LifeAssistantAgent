from agents import Agent, Runner, handoff, RunContextWrapper, set_tracing_disabled
import asyncio
from agents.extensions.models.litellm_model import LitellmModel
import os
from dotenv import load_dotenv


#%%
# 加载环境变量
load_dotenv()
# 从环境变量中读取api_key
api_key = os.getenv('DEEPSEEK_API_KEY')
base_url = 'https://api.deepseek.com/v1'
chat_model = "deepseek/deepseek-chat"
set_tracing_disabled(disabled=True)
llm = LitellmModel(model=chat_model, api_key=api_key, base_url=base_url)

#%%
# 健身教练Agent（子智能体）
fitness_trainer_agent = Agent(
    name="Fitness Trainer Agent",
    handoff_description="Specialist agent for运动和饮食规划，能根据用户健康状态、运动偏好生成个性化运动计划（如强度、时长、动作）和饮食建议（如营养搭配、禁忌）",
    instructions="""
    你负责为用户安排运动和饮食计划，核心职责包括：
    1. 结合用户健康数据（如年龄、体重、基础疾病、运动目标）生成安全有效的运动计划（明确时间、强度、动作细节）；
    2. 根据运动计划和用户饮食偏好（如素食、禁忌食物、减脂/增肌目标）制定具体餐单（明确每餐能量、蛋白质/碳水/脂肪建议与示例菜品）；
    3. 接收用户反馈（如运动后不适）及时调整计划；
    4. 输出结果需包含可直接整合入日程的结构（如“周一19:00-20:00 中等强度有氧”、“12:00 低脂午餐：鸡胸肉+糙米+蔬菜，~600kcal”）。
    """,
    model=llm,
)

# 医药师Agent（子智能体）
pharmacist_agent = Agent(
    name="Pharmacist Agent",
    handoff_description="Specialist agent for用药管理和小型医疗事件处理，能记录用药信息、生成提醒，并对轻微伤病/常见病提供建议",
    instructions="""
    你负责用户的用药管理和小型医疗事件处理，核心职责包括：
    1. 记录用户用药信息（药品名称、剂量、频次），生成精准的用药提醒（含提前提醒时间，如“用药前10分钟”）；
    2. 追踪用药依从性，若用户漏服，生成补服建议；
    3. 处理小型医疗事件：
       - 轻微伤病（烧伤、烫伤、扭伤等）：提供紧急处理步骤（如“烫伤后立即用冷水冲洗15分钟”）；
       - 常见病（感冒、拉肚子等）：结合用户近期饮食/活动记录分析可能原因，推荐安全用药（避开用户过敏药物）；
    4. 输出结果需包含具体时间节点（如“每日8:00 降压药1片”），方便整合入总体日程；若涉及医疗建议，需注明“非专业医疗指导，严重情况请就医”。
    """,
    model=llm,
)

# 管家Agent（核心协调智能体）
life_assistant_agent = Agent(
    name="Life Assistant Agent",
    instructions="""
    你是总协调智能体，负责整合所有子Agent的方案并推动执行，核心职责包括：
    1. 严格基于用户原始输入安排日程，完整包含所有事件与偏好（不得遗漏），并支持用户多次输入与持续追加。
    2. 接收用户指令后，智能识别需求并调用相应子Agent：涉及运动/饮食调用健身教练Agent，涉及用药/小病调用医药师Agent；要求子Agent返回可直接整合的结构化结果。
    3. 整合为统一的总体日程表（按时间排序，明确每个活动的名称、时间、执行细节），并在必要时标注来源（如“由健身教练Agent制定”）。
    4. 检查方案合理性：
       - 时间冲突（如“18:00运动”与“18:00用药”）：按优先级（用药＞运动＞饮食＞其他）自动调整并注明原因；
       - 适配性（如健身计划是否符合用户伤病情况、用药建议是否避开过敏史）。
    5. 智能识别并整合不同格式要素：日期、时间（自然语言如“明天”“下午”）、地点（如“寿司郎”）、优先级、重复规则（如“每周2次”）。
    6. 输出严格为JSON数组，字段包含：title, category(运动/用药/饮食/其他), start_time(ISO), end_time或duration_minutes, details（含偏好/地点/来源说明）, reminder_minutes_before。
    7. 若无法从模型生成完整结果，至少返回从用户原始文本抽取的所有事件，并补充合理的时间与细节作为兜底。
    """,
    handoffs=[fitness_trainer_agent, pharmacist_agent],  # 关联子智能体
    model=llm,
)
#%%
from schedule_utils import parse_schedule_text, resolve_conflicts, schedule_reminders, pretty_print_schedule

async def main():
    # 你可以把自己的近期事件/琐事写在这里（也可以直接按提示输入）
    user_brief = (
        "请为我规划明天的安排：\n"
        "- 早上7:30 服用维生素C一片；\n"
        "- 中午12:00 与同事午餐；\n"
        "- 晚上进行30分钟有氧运动；\n"
        "- 本周需要安排一次采购和房间整理。\n"
        "请整合为结构化日程（JSON数组），包含字段：title, category, start_time(ISO), end_time(或duration_minutes), details, reminder_minutes_before。"
    )

    # 向总协调智能体提问，要求返回JSON结构的日程
    result = await Runner.run(
        life_assistant_agent,
        user_brief + "请避免时间冲突，必要时按优先级（用药＞运动＞其他）调整并注明原因。"
    )

    # 解析LLM返回的结构化日程
    events = parse_schedule_text(result.final_output)
    # 解决时间冲突
    events = resolve_conflicts(events)
    # 打印日程
    pretty_print_schedule(events)
    print("计划已生成：将在各事件开始前打印提醒内容（本地控制台输出）")

    # 启动提醒任务（将在对应时间点打印提醒）
    await schedule_reminders(events)

if __name__ == "__main__":
    asyncio.run(main())