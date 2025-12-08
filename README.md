# CJudge

[复旦大学 elearning 平台](https://elearning.fudan.edu.cn/) C 程序设计作业辅助评分



## 环境配置 

1. clone 本仓库

2. 安装 uv（一个快速的 Python 包管理器）：

    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```

3. 使用 uv 同步所有的包配置：

    ```bash
    uv sync
    ```

    如果解析 .rar 报错，请手动下载 .rar 文件工具，例如：
    
    ```bash
    sudo apt install unrar
    ```

4. 安装 playwright 包的 chromium 支持：

    ```
    playwright install chromium
    ```



## 运行

1. 配置自己的 api_key 等参数。在 `config` 目录创建 `config.toml` 文件（可从示例复制）：

    cp config/config.example.toml config/config.toml

2. 编辑 `config/config.toml` 添加：待修改作业、elearning 帐号 以及 LLM Api 信息：

    ````toml
    [web]
    gui = false
    
    [homework]
    name = ""
    file_path = ""
    
    [elearning]
    username = ""
    password = ""
    temp_folder = ""
    
    [llm]
    chat_model = "" 
    base_url = "" 
    api_key = "" 
    
    ````
    
3. 使用 uv 运行程序：

    ````bash
    uv run main.py
    ````

    playwright 将开启浏览器，并且自动化下载文件到 temp_folder 目录，依次对学生作业进行评分。

