"""两个对话框：需求输入、关于。"""

from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtWidgets import QVBoxLayout, QTextEdit, QLabel, QDialog, QDialogButtonBox


class PromptInputDialog(QDialog):
    """自定义输入对话框，支持回车提交和Ctrl+回车换行"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("输入需求")
        self.setFixedSize(500, 300)
        
        layout = QVBoxLayout(self)
        
        # 标签
        label = QLabel("请输入你想要生成的应用需求描述：")
        layout.addWidget(label)
        
        # 输入框
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("（例如：用PyQt6创建一个窗口，包含一个按钮和一个标签）")
        self.text_edit.setFocus()
        layout.addWidget(self.text_edit)
        
        # 为输入框安装事件过滤器，捕获键盘事件
        self.text_edit.installEventFilter(self)
        
        # 提示标签
        hint_label = QLabel("提示：Enter 提交 | Ctrl+Enter 换行")
        hint_label.setStyleSheet("color: #888888; font-size: 12px;")
        layout.addWidget(hint_label)
        
        # 按钮
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        # 存储结果
        self.result_text = ""
        
    def eventFilter(self, obj, event):
        """事件过滤器，捕获输入框的键盘事件"""
        if obj == self.text_edit and event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    # Ctrl+Enter：手动插入换行符
                    cursor = self.text_edit.textCursor()
                    cursor.insertText("\n")
                    return True
                else:
                    # Enter：提交（拦截并调用accept）
                    self.accept()
                    return True
        return super().eventFilter(obj, event)
            
    def accept(self):
        """确认提交"""
        self.result_text = self.text_edit.toPlainText()
        super().accept()
        
    def get_text(self):
        """获取输入的文本"""
        return self.result_text


class AboutDialog(QDialog):
    """关于对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("关于Follow Me")
        self.setFixedSize(400, 300)
        
        layout = QVBoxLayout(self)
        
        # 标题
        title = QLabel("Follow Me")
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # 版本信息
        version = QLabel("版本 1.0.0")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)
        
        # 描述
        description = QLabel(
            "这是一个基于PyQt6开发的代码编辑器，具有AI辅助的代码临摹功能。\n\n"
            "主要功能：\n"
            "• 完整的代码编辑器功能\n"
            "• Python语法高亮\n"
            "• 文件保存和打开\n"
            "• AI代码生成\n"
            "• 代码临摹学习模式"
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        
        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
