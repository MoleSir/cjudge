from dataclasses import dataclass
from playwright.sync_api import Page
import os
import logging
from typing import Tuple, List, Dict
from enum import Enum
from cjudge.error import add_context


class StudentState(Enum):
    NoSubmit = 0
    NoScore = 1
    Score = 2


@dataclass
class Student:
    id: str
    name: str
    state: StudentState
    url: str


MAIN_URL = 'https://elearning.fudan.edu.cn'
LOGIN_URL = 'https://elearning.fudan.edu.cn/login'


@add_context('elearning login')
def elearning_login(
        page: Page, 
        username: str,
        password: str,
        timeout: int = 60000
):
    page.goto(LOGIN_URL)
    page.wait_for_selector("#content_login > div:nth-child(2) > div:nth-child(1) > form", timeout=timeout)
    page.fill("#content_login > div:nth-child(2) > div:nth-child(1) > form > div:nth-child(3) > div > div > input", username)
    page.fill("#content_login > div:nth-child(2) > div:nth-child(1) > form > div:nth-child(4) > div > div > input", password)
    page.click("#content_login > div:nth-child(2) > div:nth-child(2) > button")
    page.wait_for_url("https://elearning.fudan.edu.cn/**", timeout=timeout)
    logging.info('登录成功')


@add_context('elearning get all stdudent')
def elearning_get_all_stdudent(
        page: Page, 
        homework: str,
        timeout: int = 60000
) -> List[Student] | None:
    page.wait_for_selector("#right-side > ul", timeout=timeout)
    todos = page.query_selector_all("#right-side > ul > li > a")

    target_href = None
    for todo in todos:
        title_el = todo.query_selector(".todo-details__title")
        if not title_el:
            continue
        title_text = title_el.inner_text().strip()  
        if homework in title_text:
            target_href = todo.get_attribute("href")
            logging.info(f"找到目标作业: {title_text}, href: {target_href}")
            break

    if not target_href:
        logging.error("未找到指定作业")
        return None

    SPEED_GRADER_URL = f"https://elearning.fudan.edu.cn{target_href}"
    page.goto(SPEED_GRADER_URL)
    page.wait_for_load_state("networkidle")
    logging.info(f"打开作业页面: {SPEED_GRADER_URL}")

    students_select = page.query_selector("#students_selectmenu")
    options = students_select.query_selector_all("option")

    students = []
    for opt in options:
        student_id = opt.get_attribute("value")
        parts = opt.inner_text().split('–')
        student_name = parts[0].strip()
        match parts[1].strip():
            case '已计分': student_state = StudentState.Score
            case '未计分': student_state = StudentState.NoScore
            case _: student_state = StudentState.NoSubmit

        if '测验学生 测验学生' == student_name: 
            continue

        students.append(Student(
            student_id,
            student_name.replace(' ', '_'),
            student_state,
            f'https://elearning.fudan.edu.cn{target_href}&student_id={student_id}'
        ))

    return students


class StudentPage:
    def __init__(self, student: Student, page: Page):
        self.student = student
        self.page = page

    @add_context('dowload files')
    def dowload_files(self, folder: str) -> List[str]:
        self.page.goto(self.student.url)
        self.page.wait_for_load_state("networkidle")
        files = self.page.query_selector_all("#submission_files_list > div")

        save_paths = []
        for f in files:
            file_name_el = f.query_selector("a.display_name.no-hover")
            file_download_el = f.query_selector("a.submission-file-download.icon-download")
            if not file_name_el or not file_download_el:
                continue

            file_name = file_name_el.inner_text().strip()

            save_path = os.path.join(folder, self.student.name, file_name)
            with self.page.expect_download() as download_info:
                file_download_el.click()
            download = download_info.value
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            download.save_as(save_path)
            logging.debug(f"下载文件: {file_name} 到: {save_path}")
            save_paths.append(save_path)

        return save_paths

    def set_score(self, score: int): 
        score_input = self.page.query_selector("#grading-box-extended")
        score_input.fill(f"{score}")

    def set_comment(self, comment: str):
        comment_box = self.page.query_selector("#speed_grader_comment_textarea")
        comment_box.fill(comment)

    def commit(self):
        submit_button = self.page.query_selector("#comment_submit_button")
        submit_button.click()

    def close(self):
        self.page.close()