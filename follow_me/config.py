"""运行时配置：能改的都放这里，密钥一律走环境变量。"""

import os

APP_NAME = "Follow Me"
VERSION = "1.0.0"

API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
API_KEY = os.environ.get("ZHIPU_API_KEY", "")   # 原版把 key 硬编码在源码里
MODEL = "glm-4"
MAX_TOKENS = 2000
REQUEST_TIMEOUT = 30
TEMPERATURE = 0.7
TOP_P = 0.9
