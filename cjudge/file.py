import logging
from typing import List, Tuple
import chardet
import docx
import pdfplumber
import zipfile
import rarfile
import os


def read_files(paths: List[str]) -> str:
    """读取 .c / .cpp / .docx 等文件，合并成文本。"""
    answers = ""

    for file_path in paths:
        try:
            if file_path.endswith(".c") or file_path.endswith(".cpp") or file_path.endswith(".txt"):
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

            elif file_path.endswith(".zip"):
                file_paths = unzip(file_path)
                answers += read_files(file_paths)

            elif file_path.endswith(".rar"):
                file_paths = unrar(file_path)
                answers += read_files(file_paths)

            else:
                logging.warning(f"Unsupported file format {file_path}, skipped.")
        except Exception as e:
            raise RuntimeError(f"read_files error: file={file_path}") from e

    return answers.strip()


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


def unzip(zip_path: str) -> List[str]:
    """解压缩 .zip，并然后文件列表"""
    if not zipfile.is_zipfile(zip_path):
        raise ValueError(f"Not a valid zip file: {zip_path}")

    base_dir = os.path.dirname(zip_path)
    base_dir = os.path.join(base_dir, 'unzip')
    os.makedirs(base_dir, exist_ok=True)
    extracted_files: List[str] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            extracted_path = os.path.abspath(os.path.join(base_dir, member.filename))
            if not extracted_path.startswith(os.path.abspath(base_dir) + os.sep):
                raise RuntimeError(f"Unsafe zip entry detected: {member.filename}")

            zf.extract(member, base_dir)
            full_path = os.path.join(base_dir, member.filename)

            if os.path.isfile(full_path):
                extracted_files.append(full_path)

    return extracted_files


def unrar(rar_path: str) -> List[str]:
    """解压 .rar，并返回所有文件路径"""
    if not rarfile.is_rarfile(rar_path):
        raise ValueError(f"Not a valid RAR file: {rar_path}")

    base_dir = os.path.dirname(rar_path)
    base_dir = os.path.join(base_dir, "unrar")
    os.makedirs(base_dir, exist_ok=True)

    extracted_files: List[str] = []
    base_abs = os.path.abspath(base_dir)

    with rarfile.RarFile(rar_path, "r") as rf:
        for member in rf.infolist():
            extracted_path = os.path.abspath(os.path.join(base_dir, member.filename))

            if not extracted_path.startswith(base_abs + os.sep):
                raise RuntimeError(f"Unsafe RAR entry detected: {member.filename}")

            rf.extract(member, base_dir)

            full_path = os.path.join(base_dir, member.filename)
            if os.path.isfile(full_path):
                extracted_files.append(full_path)

    return extracted_files



if __name__ == '__main__':
    print(unrar('./temp/25303040003_孙培铭/11_27_homework.rar'))