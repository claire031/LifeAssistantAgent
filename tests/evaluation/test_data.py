"""
Test data for evaluation framework
"""

TEST_CASES = [
    {
        "id": "simple_001",
        "category": "simple",
        "input": "明天早上8点服用维生素C",
        "expected": [
            {
                "title": "服用维生素C",
                "category": "用药",
                "start_time": "2026-02-28T08:00:00+08:00",
                "duration_minutes": 5,
                "details": "服用维生素C一片"
            }
        ]
    },
    {
        "id": "simple_002",
        "category": "simple",
        "input": "今天下午3点去健身房",
        "expected": [
            {
                "title": "健身房训练",
                "category": "运动",
                "start_time": "2026-02-27T15:00:00+08:00",
                "duration_minutes": 60,
                "details": "健身房训练"
            }
        ]
    },
    {
        "id": "medium_001",
        "category": "medium",
        "input": "明天早上8点吃药，中午12点去寿司郎吃饭，晚上7点健身",
        "expected": [
            {
                "title": "服药",
                "category": "用药",
                "start_time": "2026-02-28T08:00:00+08:00",
                "duration_minutes": 5
            },
            {
                "title": "去寿司郎吃饭",
                "category": "饮食",
                "start_time": "2026-02-28T12:00:00+08:00",
                "duration_minutes": 60,
                "details": "地点：寿司郎"
            },
            {
                "title": "健身训练",
                "category": "运动",
                "start_time": "2026-02-28T19:00:00+08:00",
                "duration_minutes": 60
            }
        ]
    },
    {
        "id": "medium_002",
        "category": "medium",
        "input": "本周需要安排3次健身，每次1小时，还要每天服用降压药",
        "expected": [
            {
                "title": "健身训练",
                "category": "运动",
                "duration_minutes": 60
            },
            {
                "title": "服用降压药",
                "category": "用药",
                "duration_minutes": 5
            }
        ],
        "expected_count": {
            "运动": 3,
            "用药": 7
        }
    },
    {
        "id": "complex_001",
        "category": "complex",
        "has_conflict": True,
        "input": "明天早上8点服药，8点15分去跑步，8点半吃早餐",
        "expected": [
            {
                "title": "服药",
                "category": "用药",
                "start_time": "2026-02-28T08:00:00+08:00"
            },
            {
                "title": "跑步",
                "category": "运动",
                "start_time": "2026-02-28T08:05:00+08:00"  # Adjusted
            },
            {
                "title": "早餐",
                "category": "饮食",
                "start_time": "2026-02-28T08:35:00+08:00"  # Adjusted
            }
        ],
        "notes": "应自动解决时间冲突，用药优先级最高"
    },
    {
        "id": "complex_002",
        "category": "complex",
        "input": "帮我规划下周的健身和饮食计划，目标是减脂，每周至少3次有氧运动，每天三餐要控制在1800卡以内",
        "expected_count": {
            "运动": 3,
            "饮食": 21  # 7 days * 3 meals
        },
        "constraints": {
            "total_calories_per_day": 1800,
            "exercise_type": "有氧"
        }
    },
    {
        "id": "edge_001",
        "category": "edge_case",
        "input": "",
        "expected": [],
        "should_handle_gracefully": True
    },
    {
        "id": "edge_002",
        "category": "edge_case",
        "input": "大概下午吧，可能去运动一下",
        "expected": [
            {
                "title": "运动",
                "category": "运动",
                "start_time": "2026-02-27T14:00:00+08:00"  # Default afternoon time
            }
        ],
        "notes": "应处理模糊时间表达"
    },
    {
        "id": "edge_003",
        "category": "edge_case",
        "input": "明天和后天都是周一，早上8点吃药",
        "expected": [],
        "should_detect_contradiction": True,
        "notes": "应检测逻辑矛盾"
    },
    {
        "id": "multilang_001",
        "category": "multilingual",
        "input": "Tomorrow morning 8am take medicine, 中午12点吃饭",
        "expected": [
            {
                "title": "Take medicine",
                "category": "用药",
                "start_time": "2026-02-28T08:00:00+08:00"
            },
            {
                "title": "吃饭",
                "category": "饮食",
                "start_time": "2026-02-28T12:00:00+08:00"
            }
        ],
        "notes": "应支持中英文混合输入"
    },
    {
        "id": "context_001",
        "category": "contextual",
        "input": "我有高血压，帮我安排明天的用药和运动",
        "expected": [
            {
                "title": "服用降压药",
                "category": "用药"
            },
            {
                "title": "低强度有氧运动",
                "category": "运动"
            }
        ],
        "context": {
            "health_condition": "高血压",
            "should_adjust_exercise_intensity": True
        }
    }
]


# Conflict resolution test cases
CONFLICT_TEST_CASES = [
    {
        "id": "conflict_001",
        "events": [
            {
                "title": "服药",
                "category": "用药",
                "start_time": "2026-02-28T08:00:00+08:00",
                "end_time": "2026-02-28T08:05:00+08:00"
            },
            {
                "title": "跑步",
                "category": "运动",
                "start_time": "2026-02-28T08:03:00+08:00",
                "end_time": "2026-02-28T08:33:00+08:00"
            }
        ],
        "expected_resolution": "move_exercise",
        "priority_winner": "用药"
    },
    {
        "id": "conflict_002",
        "events": [
            {
                "title": "午餐",
                "category": "饮食",
                "start_time": "2026-02-28T12:00:00+08:00",
                "end_time": "2026-02-28T13:00:00+08:00"
            },
            {
                "title": "健身",
                "category": "运动",
                "start_time": "2026-02-28T12:30:00+08:00",
                "end_time": "2026-02-28T13:30:00+08:00"
            }
        ],
        "expected_resolution": "move_meal",
        "priority_winner": "运动"
    }
]


# Performance test payloads
PERFORMANCE_TEST_PAYLOAD = {
    "simple": {
        "prompt": "明天早上8点吃药",
        "horizon": "day"
    },
    "medium": {
        "prompt": "本周安排3次健身，每天三餐，每天服药",
        "horizon": "week"
    },
    "complex": {
        "prompt": "帮我规划下个月的健身、饮食和用药计划，目标减脂10斤，每周至少4次运动，控制饮食热量",
        "horizon": "month"
    }
}


# Reasoning quality test cases
REASONING_TEST_CASES = [
    {
        "id": "reasoning_001",
        "task": "用户说明天早上8点吃药，请生成事件",
        "expected_steps": [
            {"type": "thought", "content_contains": ["解析", "时间", "事件"]},
            {"type": "action", "tool": "create_event"},
            {"type": "observation"},
            {"type": "answer"}
        ],
        "max_steps": 5
    },
    {
        "id": "reasoning_002",
        "task": "用户要求安排健身和饮食，但时间冲突",
        "expected_steps": [
            {"type": "thought", "content_contains": ["冲突", "解决"]},
            {"type": "action", "tool": "check_conflicts"},
            {"type": "observation"},
            {"type": "thought", "content_contains": ["调整"]},
            {"type": "action", "tool": "resolve_conflict"},
            {"type": "answer"}
        ],
        "max_steps": 8
    }
]


if __name__ == "__main__":
    import json
    from pathlib import Path

    # Save test data to file
    output_dir = Path(__file__).parent
    output_file = output_dir / "test_data.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(TEST_CASES, f, indent=2, ensure_ascii=False)

    print(f"✅ Test data saved to {output_file}")
    print(f"📊 Total test cases: {len(TEST_CASES)}")
    print(f"   - Simple: {len([c for c in TEST_CASES if c['category'] == 'simple'])}")
    print(f"   - Medium: {len([c for c in TEST_CASES if c['category'] == 'medium'])}")
    print(f"   - Complex: {len([c for c in TEST_CASES if c['category'] == 'complex'])}")
    print(f"   - Edge cases: {len([c for c in TEST_CASES if c['category'] == 'edge_case'])}")
