import os


class Config:
    DEFAULT_MAX_ROUNDS = 5
    
    MAX_ARITHMETIC_CHARS = 100
    MAX_ARITHMETIC_LENGTH = 50
    
    FILE_TOOLS_ROOT = os.path.dirname(os.path.abspath(__file__))
    
    STUB_MODEL_RESPONSE = "我是离线桩模型，已成功处理您的请求。"
    STUB_EXPECTED_SUBSTRING = "离线桩模型"
    
    REQUEST_TIMEOUT = 30
    MAX_RETRIES = 0
    
    @classmethod
    def get_file_root(cls) -> str:
        return cls.FILE_TOOLS_ROOT
    
    @classmethod
    def get_max_rounds(cls) -> int:
        return cls.DEFAULT_MAX_ROUNDS
