from cjudge.config import LLMConfig
import logging
import json
from typing import List, Tuple
from openai import OpenAI
import chardet
import docx
import pdfplumber


def read_pdf(file_path: str) -> str:
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text += page.extract_text() + "\n"
    return text


def read_docx(path: str) -> str:
    """提取 .docx 文本内容"""
    doc = docx.Document(path)
    return "\n".join([p.text for p in doc.paragraphs])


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
…题目文本…
</QUESTIONS>

<ANSWERS>
…学生提交的 C/C++ 代码文本…
</ANSWERS>

# 3. 评分规则
每份作业满分 100 分，宽松评分：

- 作答完整且逻辑基本正确：90-100 分
- 重要错误或缺题：适当扣分
- 只要有明显完成且运行逻辑正确，最低分为 90 分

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

    def _read_files(self, paths: List[str]) -> str:
        """读取 .c / .cpp / .docx 等文件，合并成文本。"""
        answers = ""

        for file_path in paths:
            if file_path.endswith(".c") or file_path.endswith(".cpp"):
                with open(file_path, "rb") as fbin:
                    raw = fbin.read()

                detect = chardet.detect(raw)
                encoding = detect.get("encoding") or "utf-8"
                text = raw.decode(encoding, errors="replace")
                answers += "\n\n" + text

            elif file_path.endswith(".docx"):
                answers += "\n\n" + read_docx(file_path)

            elif file_path.endswith(".pdf"):
                answers += "\n\n" + read_pdf(file_path)

            else:
                logging.warning(f"Unsupported file format {file_path}, skipped.")

        return answers.strip()

    def judge_homework(self, questions: str, file_paths: List[str], temperature: float = 0.2) -> Tuple[int, str]:
        answers = self._read_files(file_paths)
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
        result = json.loads(raw)

        return result['score'], result['comment']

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
        summary_json = json.loads(summary_content)

        return summary_json