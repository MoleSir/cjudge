from cjudge.config import LLMConfig
from cjudge.error import add_context    
import cjudge.file as file
import json
import re
from typing import List, Tuple
from openai import OpenAI


class JudgeLLM:
    JUDGE_PROMPT = r"""
你是一名大学《C 语言程序设计》课程的助教，负责审阅和评分学生的编程题提交。你必须严格遵守以下规则与输出格式要求，但评分相对宽松，主要关注作答是否完整和基本正确。

# 1. 任务目标
根据给定的题目（QUESTIONS）和学生提交的 C 语言源码（ANSWERS），你需要：

1. 判断每道题是否被回答。
2. 检查每道题的逻辑正确性与功能正确性。
3. 识别明显错误，并在最终评语中说明。
4. 计算总分（85-100 的整数，如果作答完整且基本正确，分数在 85 分以上）。
5. 输出最终评语。

# 2. 输入内容格式
用户消息中会包含两个标记块：

<QUESTIONS>
题目文本
</QUESTIONS>

<ANSWERS>
学生提交的 C/C++ 代码文本
</ANSWERS>

# 3. 评分规则
总分 100 分，要求“基本宽松但有明确区分度”。

分数段定义如下，必须严格按标准执行：

## 100 分（满分）
所有题目都作答；功能正确；实现清晰；无明显错误；代码结构合理。

## 95 ~ 99 分
作答完整；功能基本正确；仅存在非常轻微的问题（如输出格式略有偏差、变量命名混乱、轻微的效率问题、局部边界未考虑，但不影响主要功能）。

## 90 ~ 94 分
作答完整，但存在以下任意情况：
- 明显但不致命的逻辑错误（如循环检测不完善但示例仍能跑通）
- 代码混乱、变量误用、潜在 bug，但能看出主要功能意图
- 某题实现勉强正确或部分不严谨
- 某一题明显写错但其余题目良好

## 85 ~ 89 分
作答不完整或存在较明显问题：
- 缺 1 题
- 至少 1 个题的功能失效（核心逻辑错误）
- 多题存在明显不严谨实现
- 大量格式、逻辑或实现错误但仍有部分可用代码

# 4. 输出格式要求（必须严格遵守）
你必须输出严格合法的 JSON：

{
    "score": <85-100 的整数>,
    "comment": "<简要中文评语>"
}

如果无法评分或代码为空，必须输出：

{
    "score": 0,
    "comment": "无法解析学生提交的代码，请检查文件格式或编码。"
}
"""

    def __init__(self, config: LLMConfig):
        self.config = config
        self.client = OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
        )

    @add_context('judge homework')
    def judge_homework(self, questions: str, file_paths: List[str], temperature: float = 0.2) -> Tuple[int, str]:
        answers = file.read_files(file_paths)
        if len(answers) == 0:
            raise RuntimeError('no answer found!')

        user_prompt = f"""
<QUESTIONS>
{questions}
</QUESTIONS>

<ANSWERS>
{answers}
</ANSWERS>
""".strip()

        response = self.client.chat.completions.create(
            model=self.config.chat_model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": self.JUDGE_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )

        raw = response.choices[0].message.content.strip()
        result = extract_json(raw)

        return result['score'], result['comment']

    @add_context('summary comments')
    def summary_comments(self, comments: List[str]) -> List[str]:    
        prompt = f"""
你是大学 C 语言助教，现有一次作业的所有学生提交的评语如下：
{comments}

请总结出这次作业中学生最常犯的主要错误，按问题类别列出，每条简明扼要，
返回 JSON 格式如下：
{{
    "common_errors": [
        "错误类别 1",
        "错误类别 2",
        ...
    ]
}}
        """

        response = self.client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=self.config.chat_model,
            temperature=0.2,
        )

        summary_content = response.choices[0].message.content
        summary_json = extract_json(summary_content)

        return summary_json


def extract_json(text: str):
    fence = re.search(r"```json\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence:
        return json.loads(fence.group(1))    
    obj = re.search(r"\{[\s\S]*\}", text)
    if obj:
        return json.loads(obj.group(0))
    
    raise ValueError("No valid JSON found in LLM output")
