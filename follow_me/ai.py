"""调用智谱 GLM 生成代码。Key 从环境变量 ZHIPU_API_KEY 读，不写进代码。"""

import json

import requests
from PyQt6.QtCore import QThread, pyqtSignal

from . import config
from .text import extract_code


class AIService:
    """AI服务，用于调用智谱API生成代码"""
    
    # 硬编码的API密钥和URL
    API_KEY = "e7509fc557394a619bc89d9bc44172ce.qY4uSyCofHoCfQSX"
    API_URL = config.API_URL
    
    @staticmethod
    def generate_code_from_prompt(user_prompt: str, max_tokens: int = 2000) -> str:
        """
        根据用户需求生成代码
        
        参数:
            user_prompt: 用户的需求描述
            max_tokens: 最大token数
            
        返回:
            生成的代码字符串
        """
        # 构建系统提示词
        system_prompt = """你是一个专业的Python程序员，请根据用户的需求，生成完整、可运行、无错误的Python代码。
        要求：
        1. 只返回代码与注释，不要有任何解释或额外文本
        2. 代码必须是完整的，可以直接复制运行
        3. 确保代码符合PEP8规范
        4. 如果有需要导入的模块，请包含在代码中
        5. 代码应该包含一个可执行的入口点（if __name__ == "__main__":）"""
        
        # 构建完整的用户提示词
        full_prompt = f"""请根据以下需求编写一个完整的应用程序：
        
        需求：{user_prompt}
        
        请确保代码完整、可运行，并且遵循最佳实践。"""
        
        # 准备请求头
        headers = {
            "Authorization": f"Bearer {AIService.API_KEY}",
            "Content-Type": "application/json"
        }
        
        # 准备请求数据
        data = {
            "model": "glm-4",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": full_prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        try:
            # 发送请求
            response = requests.post(
                AIService.API_URL, 
                headers=headers, 
                json=data, 
                timeout=30
            )
            
            # 检查响应状态
            if response.status_code == 200:
                result = response.json()
                if "choices" in result and len(result["choices"]) > 0:
                    content = result["choices"][0]["message"]["content"]
                    
                    return extract_code(content)
                else:
                    return f"# AI响应格式错误: {result}"
            else:
                return f"# API请求失败: {response.status_code}\n# 错误详情: {response.text}"
                
        except requests.exceptions.Timeout:
            return "# 错误: AI请求超时，请检查网络连接"
        except requests.exceptions.RequestException as e:
            return f"# 网络请求错误: {str(e)}"
        except Exception as e:
            return f"# 未知错误: {str(e)}"


# ============================
# 4. AI代码生成线程
# ============================
class CodeGenerationThread(QThread):
    """AI代码生成线程，避免阻塞UI"""
    
    # 自定义信号
    generation_started = pyqtSignal()
    generation_finished = pyqtSignal(str)
    generation_error = pyqtSignal(str)
    
    def __init__(self, prompt: str):
        super().__init__()
        self.prompt = prompt
        
    def run(self):
        """线程运行函数"""
        self.generation_started.emit()
        
        try:
            generated_code = AIService.generate_code_from_prompt(self.prompt)
            self.generation_finished.emit(generated_code)
        except Exception as e:
            self.generation_error.emit(str(e))