from cjudge.elearning import elearning_login, elearning_get_all_stdudent, StudentPage, Student, StudentState
from cjudge.config import load_config, Config
from cjudge.llm import JudgeLLM
import logging
from playwright.sync_api import sync_playwright


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    config = load_config('./config/config.toml')

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        elearning_login(page, config.elearning.username, config.elearning.password)
        students = elearning_get_all_stdudent(page, config.homework.name)

        with open(config.homework.file_path) as file:
            questions = file.read()

        llm = JudgeLLM(config.llm)
        comments = []

        for student in students:
            if student.state == StudentState.NoSubmit:
                logging.info(f'{student.name} 没有提交作业')
                continue

            stu_page = StudentPage(student, page) 
            submit_file_paths = stu_page.dowload_files('./temp')

            try:
                score, comment = llm.judge_homework(questions, submit_file_paths)
                logging.info(f'批改 {student.name} 作业的结果, 得分: {score}, 评论: {comment}')
                stu_page.set_score(score)
                stu_page.set_comment(comment)
                stu_page.commit()
                comments.append(comment)

            except Exception as e:
                logging.error(f'批改 {student.name} 作业报错：{str(e)}')
                continue

        summarys = llm.summary_comments(comments)
        for summary in summarys:
            logging.info(summary)

        browser.close()

    
if __name__ == "__main__":
    main()
