# Follow Me — 带 AI 辅助的代码编辑器

一个 PyQt6 代码编辑器，用来「临摹」代码：输入一句需求，让模型生成一段可运行的代码，然后照着它在编辑器里手打一遍。
语法高亮、行号栏、当前行高亮、查找替换、文件打开保存都是自己写的；AI 那一侧走智谱 GLM。

## 玩法

1. 菜单里点「生成代码」，输入需求（Enter 提交，Ctrl+Enter 换行）
2. 模型返回的代码会放进编辑器，开「临摹模式」后可以对照着敲
3. 保存 / 另存为照常

## 运行

```bash
pip install -r requirements.txt
set ZHIPU_API_KEY=你的key      # PowerShell: $env:ZHIPU_API_KEY="..."
python main.py                 # 或 python -m follow_me
```

**Key 走环境变量**，不写在源码里（原版是硬编码的）。

## 结构

```
follow_me/
  config.py       模型地址、超时、max_tokens、Key 来源
  text.py         从模型回复里剥掉 ``` 围栏 —— 纯函数，可单测
  highlighter.py  Python 语法高亮
  editor.py       代码编辑器 + 行号栏
  ai.py           AIService（调 GLM）与 CodeGenerationThread（不卡界面）
  dialogs.py      需求输入框、关于框
  ui.py           主窗口与启动
tests/test_text.py  4 个用例
```

## 测试

```bash
python -m unittest discover -s tests
```

无头冒烟（不弹窗口）：

```bash
set QT_QPA_PLATFORM=offscreen
python -c "from PyQt6.QtWidgets import QApplication; from follow_me.ui import MainWindow; a=QApplication([]); w=MainWindow(); print(w.windowTitle())"
```

## 打包

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --icon icon.ico main.py
```

## 与原版的差别

- **硬编码的 API Key 移出源码**，改读环境变量 `ZHIPU_API_KEY`（原版那个 key 已经进了 git 历史）
- 从模型回复里剥 ``` 围栏的逻辑抽成 `text.extract_code()`，并补了 4 个用例
- 单文件 1419 行拆成 8 个模块；`QApplication` 只在 `run()` 里创建，`import` 不再副作用
- 行为没有改动：仍然是原来的编辑器、原来的两段提示词、原来的 30 秒超时

## License

MIT
