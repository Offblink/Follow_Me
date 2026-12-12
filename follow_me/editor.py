"""代码编辑器控件：行号栏、滚动同步、当前行高亮。"""

from PyQt6.QtCore import Qt, QSize, pyqtSignal, QRect
from PyQt6.QtGui import QFont, QColor, QTextCharFormat, QPainter, QTextCursor, QTextFormat, QKeyEvent
from PyQt6.QtWidgets import QWidget, QTextEdit, QPlainTextEdit
import sys
import re
from .highlighter import PythonHighlighter


class CodeEditor(QPlainTextEdit):
    """自定义代码编辑器，基于QPlainTextEdit实现"""
    
    # 自定义信号
    text_changed = pyqtSignal()
    line_verified = pyqtSignal(int, bool)  # 行号, 是否正确
    imitation_completed = pyqtSignal(bool)  # 是否完成所有代码
    request_force_newline = pyqtSignal(int, str, str)  # 行号, 用户输入, 模板
    
    def __init__(self, main_window=None):
        super().__init__(main_window)
        
        # 主窗口引用，用于控制提示标签
        self.main_window = main_window
        
        # 编辑器状态
        self.is_imitation_mode = False
        self.template_lines = []  # 模板代码行
        self.current_imitation_line = 0  # 当前临摹的行号
        self.allow_force_newline = False  # 是否允许强制换行
        self.error_lines = set()  # 错误的行号
        self.template_formats = {}  # 模板行格式
        self.error_formats = {}  # 错误行格式
        
        # 颜色定义（必须在highlight_current_line之前）
        self.COLORS = {
            "background": QColor("#ffffff"),
            "foreground": QColor("#000000"),
            "line_number_bg": QColor("#f0f0f0"),
            "line_number_fg": QColor("#888888"),
            "current_line_bg": QColor("#f5f5f5"),
            "selection_bg": QColor("#c0e0ff"),
            "template_text": QColor("#888888"),  # 模板文本颜色
            "error_text": QColor("#ff4444"),     # 错误文本颜色
            "error_flag": QColor("#ff4444"),     # 错误标志颜色
            "correct_text": QColor("#000000"),   # 正确文本颜色
        }
        
        # 跟踪错误行
        self.error_lines = set()
        
        # 跟踪被忽略的错误行（黄色）
        self.ignore_lines = set()
        
        # 设置字体
        font = QFont("Consolas" if sys.platform == "win32" else "Monospace", 12)
        self.setFont(font)
        
        # 设置行号区域
        self.line_number_area = LineNumberArea(self)
        
        # 设置高亮器
        self.highlighter = PythonHighlighter(self.document())
        
        # 连接信号
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)
        self.cursorPositionChanged.connect(self._on_imitation_cursor_moved)
        self.textChanged.connect(self._on_imitation_text_changed)
        
        # 初始更新
        self.update_line_number_area_width(0)
        self.highlight_current_line()
        
        # 设置编辑器属性
        self.setTabStopDistance(40)  # 4个字符的宽度
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        
        # 设置样式
        self.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {self.COLORS['background'].name()};
                color: {self.COLORS['foreground'].name()};
                selection-background-color: {self.COLORS['selection_bg'].name()};
                font-family: 'Consolas', 'Monospace';
                font-size: 12px;
            }}
        """)
        
    def line_number_area_width(self):
        """计算行号区域的宽度"""
        digits = 1
        count = max(1, self.blockCount())
        while count >= 10:
            count //= 10
            digits += 1
        space = 10 + self.fontMetrics().horizontalAdvance('9') * digits
        return space
    
    def update_line_number_area_width(self, _):
        """更新行号区域宽度"""
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)
    
    def update_line_number_area(self, rect, dy):
        """更新行号区域"""
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), 
                                        self.line_number_area.width(), rect.height())
        
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)
    
    def resizeEvent(self, event):
        """重设大小事件"""
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(), 
                 self.line_number_area_width(), cr.height())
        )
    
    def highlight_current_line(self):
        """高亮当前行"""
        extra_selections = []
        
        if not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()
            line_color = self.COLORS["current_line_bg"]
            selection.format.setBackground(line_color)
            selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()
            extra_selections.append(selection)
        
        self.setExtraSelections(extra_selections)
    
    def line_number_area_paint_event(self, event):
        """绘制行号区域"""
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), self.COLORS["line_number_bg"])
        
        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()
        
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                
                # 如果该行有错误，在左侧画一个圆圈标记
                if block_number in self.error_lines and self.is_imitation_mode:
                    # 检查是否被忽略（黄色）
                    if block_number in self.ignore_lines:
                        painter.setBrush(QColor("#ffaa00"))  # 黄色
                    else:
                        painter.setBrush(self.COLORS["error_flag"])  # 红色
                    painter.setPen(Qt.PenStyle.NoPen)
                    circle_radius = 7  # 圆圈大小
                    circle_y = int(top + (self.fontMetrics().height() / 2))
                    painter.drawEllipse(
                        2,  # x 位置（在行号左侧）
                        circle_y - circle_radius,  # y 位置
                        circle_radius * 2,  # 宽度
                        circle_radius * 2   # 高度
                    )
                
                # 绘制行号
                painter.setPen(self.COLORS["line_number_fg"])
                painter.drawText(0, int(top), 
                               self.line_number_area.width() - 5, 
                               self.fontMetrics().height(),
                               Qt.AlignmentFlag.AlignRight, number)
            
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1
    
    def enter_imitation_mode(self, template_code: str):
        """进入临摹模式"""
        self.is_imitation_mode = True
        self.current_imitation_line = 0
        self.allow_force_newline = False
        self.error_lines.clear()
        self.template_formats.clear()
        self.error_formats.clear()

        # 保存模板代码
        self.template_lines = template_code.split('\n')

        # 清空编辑器
        self.clear()

        # 设置为非只读
        self.setReadOnly(False)

        # 在独立提示标签中显示当前行参考代码
        if len(self.template_lines) > 0:
            self._update_hint_label(0)
        
    def exit_imitation_mode(self, completed=False):
        """退出临摹模式"""
        # 保存当前光标位置
        cursor = self.textCursor()
        cursor_pos = cursor.position()
        
        self.is_imitation_mode = False
        self.template_lines = []
        self.current_imitation_line = 0
        self.allow_force_newline = False
        self.error_lines.clear()
        self.template_formats.clear()
        self.error_formats.clear()
        self.ignore_lines.clear()
        
        # 恢复正常编辑
        self.setReadOnly(False)
        
        # 清除所有特殊样式
        self._clear_all_styles()
        
        # 恢复光标位置
        cursor.setPosition(cursor_pos)
        self.setTextCursor(cursor)
        
        # 隐藏提示标签
        if self.main_window:
            self.main_window.imitation_hint_label.hide()
        
        # 发射信号（携带是否完成的信息）
        self.imitation_completed.emit(completed)

    def _update_hint_label(self, line_index: int):
        """更新提示标签显示当前行参考代码"""
        if self.main_window:
            if line_index < len(self.template_lines):
                hint_text = f"参考代码 (第{line_index + 1}行): {self.template_lines[line_index]}"
                self.main_window.imitation_hint_label.setText(hint_text)
                self.main_window.imitation_hint_label.show()
            else:
                self.main_window.imitation_hint_label.hide()
        
        self.current_imitation_line = line_index

    def _on_imitation_cursor_moved(self):
        """当光标位置变化时，更新提示标签显示当前行的参考代码"""
        if not self.is_imitation_mode:
            return
        
        cursor = self.textCursor()
        current_line = cursor.blockNumber()
        
        # 如果当前行与提示标签显示的行不同，则更新
        if current_line != self.current_imitation_line:
            if current_line < len(self.template_lines):
                self._update_hint_label(current_line)

    def _on_imitation_text_changed(self):
        """当文本变化时，检查并标红不匹配的行"""
        if not self.is_imitation_mode:
            return
        
        # 阻止信号递归触发
        self.blockSignals(True)
        
        try:
            # 遍历已输入的每一行，检查是否匹配
            for i in range(min(self.blockCount(), len(self.template_lines))):
                block = self.document().findBlockByNumber(i)
                user_text = block.text()
                template_line = self.template_lines[i]
                
                # 检查是否匹配（忽略空格和注释差异）
                is_correct = self._is_line_matching(user_text, template_line)
                
                if not is_correct and user_text.strip():
                    # 不匹配且非空行，添加到错误行集合并标红
                    self.error_lines.add(i)
                    self._highlight_line_red(i)
                else:
                    # 匹配或空行，从错误行集合移除并清除红色
                    self.error_lines.discard(i)
                    self._clear_line_highlight(i)
            
            # 触发行号区域重绘，以更新错误标志
            self.line_number_area.update()
        finally:
            # 恢复信号
            self.blockSignals(False)

    def _highlight_line_red(self, line_index: int):
        """将指定行标红"""
        block = self.document().findBlockByNumber(line_index)
        cursor = QTextCursor(block)
        
        # 选择整行
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        
        # 设置红色格式
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#ff0000"))
        cursor.setCharFormat(fmt)

    def _clear_line_highlight(self, line_index: int):
        """清除指定行的红色标记（恢复默认颜色）"""
        block = self.document().findBlockByNumber(line_index)
        cursor = QTextCursor(block)
        
        # 选择整行
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        
        # 恢复默认格式
        fmt = QTextCharFormat()
        fmt.setForeground(self.COLORS["foreground"])
        cursor.setCharFormat(fmt)

    def _apply_template_style(self):
        """应用模板样式（灰色）到整个文档"""
        cursor = QTextCursor(self.document())
        cursor.select(QTextCursor.SelectionType.Document)
        
        # 创建灰色文本格式
        fmt = QTextCharFormat()
        fmt.setForeground(self.COLORS["template_text"])
        
        # 应用格式
        cursor.mergeCharFormat(fmt)
        
    def _clear_all_styles(self):
        """清除所有特殊样式（保留 Python 语法高亮）"""
        # 重新设置高亮器以恢复语法高亮
        self.highlighter.rehighlight()
        
    def _lock_to_current_line(self):
        """锁定到当前行，不允许编辑其他行"""
        # 在临摹模式下，我们通过事件过滤来控制
        pass
        
    def _update_line_style(self, line: int, is_correct: bool):
        """更新行样式"""
        if line < 0 or line >= self.document().blockCount():
            return
            
        # 获取指定行的文本块
        block = self.document().findBlockByNumber(line)
        cursor = QTextCursor(block)
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        
        # 创建格式
        fmt = QTextCharFormat()
        
        if is_correct:
            # 正确：黑色
            fmt.setForeground(self.COLORS["correct_text"])
        else:
            # 错误：红色
            fmt.setForeground(self.COLORS["error_text"])
            self.error_lines.add(line)
        
        # 应用格式
        cursor.mergeCharFormat(fmt)
        
    def keyPressEvent(self, event: QKeyEvent):
        """处理键盘事件，实现临摹模式的特殊逻辑和缩进功能"""
        # 处理 Tab 和 Shift+Tab 缩进（只在有选中内容时）
        if event.key() == Qt.Key.Key_Tab and self.textCursor().hasSelection():
            self._handle_tab_indent(event)
            return
        
        if not self.is_imitation_mode:
            super().keyPressEvent(event)
            return

        # 获取当前行
        cursor = self.textCursor()
        current_line = cursor.blockNumber()
        block = cursor.block()
        user_text = block.text()

        # 检查是否是回车键
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            # 获取模板行
            if current_line < len(self.template_lines):
                template_line = self.template_lines[current_line]

                # 检查是否匹配（忽略空格和注释差异）
                is_correct = self._is_line_matching(user_text, template_line)

                if is_correct or not user_text.strip():
                    # 正确或为空：正常换行
                    self.allow_force_newline = False
                    super().keyPressEvent(event)
                    new_line_index = current_line + 1

                    # 检查是否完成所有行
                    if new_line_index >= len(self.template_lines):
                        self.exit_imitation_mode(True)
                    else:
                        # 更新提示标签显示下一行参考代码
                        self._update_hint_label(new_line_index)
                else:
                    # 不一致：检查是否可以强制换行
                    if self.allow_force_newline:
                        # 第二次回车，强制换行
                        self.allow_force_newline = False
                        super().keyPressEvent(event)
                        new_line_index = current_line + 1

                        if new_line_index >= len(self.template_lines):
                            self.exit_imitation_mode(True)
                        else:
                            self._update_hint_label(new_line_index)
                    else:
                        # 第一次回车，显示提示
                        self.allow_force_newline = True
                        self.request_force_newline.emit(
                            current_line, user_text, template_line
                        )
                        return
            else:
                # 超出模板行数，正常换行
                super().keyPressEvent(event)
        else:
            # 其他按键，正常处理
            super().keyPressEvent(event)
    
    def _handle_tab_indent(self, event):
        """处理 Tab 和 Ctrl+Tab 缩进"""
        cursor = self.textCursor()
        start_pos = cursor.selectionStart()
        end_pos = cursor.selectionEnd()
        
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            # Ctrl+Tab：减少缩进
            self._unindent_selected_lines(start_pos, end_pos)
        else:
            # Tab：增加缩进
            self._indent_selected_lines(start_pos, end_pos)
    
    def _indent_selected_lines(self, start_pos, end_pos):
        """为选中的行添加缩进"""
        start_block = self.document().findBlock(start_pos)
        end_block = self.document().findBlock(end_pos)
        
        cursor = QTextCursor(self.document())
        
        block = start_block
        while block.isValid() and block <= end_block:
            cursor.setPosition(block.position())
            cursor.insertText("    ")  # 添加4个空格作为缩进
            block = block.next()
    
    def _unindent_selected_lines(self, start_pos, end_pos):
        """为选中的行减少缩进"""
        start_block = self.document().findBlock(start_pos)
        end_block = self.document().findBlock(end_pos)
        
        cursor = QTextCursor(self.document())
        
        block = start_block
        while block.isValid() and block <= end_block:
            text = block.text()
            if text.startswith("    "):
                # 移除4个空格
                cursor.setPosition(block.position())
                cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 4)
                cursor.removeSelectedText()
            elif text.startswith(" "):
                # 移除单个空格
                cursor.setPosition(block.position())
                cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor)
                cursor.removeSelectedText()
            block = block.next()

    def _is_line_matching(self, user_text: str, template_line: str) -> bool:
        """检查用户输入与模板行是否匹配（忽略空格和注释差异）"""
        import re

        # 提取代码部分（去除注释）
        def remove_comment(line):
            if '#' in line:
                return line.split('#')[0]
            return line

        user_code = remove_comment(user_text)
        template_code = remove_comment(template_line)

        # 规范化空格：去除首尾空格，将连续空格替换为单个空格
        user_normalized = re.sub(r'\s+', ' ', user_code.strip())
        template_normalized = re.sub(r'\s+', ' ', template_code.strip())

        # 比较规范化后的代码
        return user_normalized == template_normalized


class LineNumberArea(QWidget):
    """行号区域部件"""
    
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
    
    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)
    
    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)
    
    def mousePressEvent(self, event):
        """处理鼠标点击事件"""
        if not self.editor.is_imitation_mode:
            super().mousePressEvent(event)
            return

        # 获取点击位置对应的行号
        cursor_pos = self.mapToGlobal(event.pos())
        editor_pos = self.editor.mapFromGlobal(cursor_pos)
        cursor = self.editor.cursorForPosition(editor_pos)
        line_number = cursor.blockNumber()

        # 如果点击的是错误行，切换忽略状态
        if line_number in self.editor.error_lines:
            if line_number in self.editor.ignore_lines:
                # 从忽略列表移除（恢复红色）
                self.editor.ignore_lines.discard(line_number)
            else:
                # 添加到忽略列表（变为黄色）并清除红色标红
                self.editor.ignore_lines.add(line_number)
                self.editor._clear_line_highlight(line_number)

            # 重绘行号区域
            self.update()
