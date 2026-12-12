"""从模型回复里抠出代码：去掉 ``` 围栏，其他文本原样返回。"""

from __future__ import annotations


def extract_code(content: str) -> str:
    """模型经常把代码包在 ```python 里，这里把围栏剥掉。"""
    if not content:
        return ""
    if "```python" in content:
        parts = content.split("```python")
        if len(parts) > 1:
            return parts[1].split("```")[0].strip()
    elif "```" in content:
        parts = content.split("```")
        if len(parts) > 1:
            return parts[1].strip()
    return content.strip()
