import tomli
from dataclasses import dataclass
from cjudge.error import add_context

@dataclass
class WebConfig:
    gui: bool


@dataclass
class LLMConfig:
    chat_model: str
    base_url: str
    api_key: str
    

@dataclass
class HomeWorkConfig:
    name: str
    file_path: str 


@dataclass
class ElearningConfig:
    username: str
    password: str
    temp_folder: str
    

@dataclass
class Config:
    web: WebConfig
    llm: LLMConfig
    homework: HomeWorkConfig
    elearning: ElearningConfig

@add_context('load config')
def load_config(config_path: str) -> Config:
    with open(config_path, "rb") as f: 
        data = tomli.load(f)

    config = Config(
        web=WebConfig(**data['web']),
        llm=LLMConfig(**data["llm"]),
        homework=HomeWorkConfig(**data["homework"]),
        elearning=ElearningConfig(**data["elearning"])
    )

    return config
