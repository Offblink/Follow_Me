"""Python 语法高亮。"""

from PyQt6.QtCore import QRegularExpression
from PyQt6.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter
import keyword


class PythonHighlighter(QSyntaxHighlighter):
    """Python语法高亮器"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 定义各种语法格式
        self.highlighting_rules = []
        
        # 关键字
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#0000FF"))
        keyword_format.setFontWeight(QFont.Weight.Bold)
        
        keywords = keyword.kwlist
        for word in keywords:
            pattern = r'\b' + word + r'\b'
            self.highlighting_rules.append((QRegularExpression(pattern), keyword_format))
        
        # 字符串
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#008000"))
        self.highlighting_rules.append((QRegularExpression(r'\".*\"'), string_format))
        self.highlighting_rules.append((QRegularExpression(r"\'.*\'"), string_format))
        
        # 注释
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#808080"))
        comment_format.setFontItalic(True)
        self.highlighting_rules.append((QRegularExpression(r'#.*'), comment_format))
        
        # 数字
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#FF00FF"))
        self.highlighting_rules.append((QRegularExpression(r'\b[0-9]+\b'), number_format))
        
        # 函数
        function_format = QTextCharFormat()
        function_format.setForeground(QColor("#000080"))
        function_format.setFontWeight(QFont.Weight.Bold)
        self.highlighting_rules.append((QRegularExpression(r'\b[A-Za-z_][A-Za-z0-9_]*\s*(?=\()'), function_format))
        
        # 类名
        class_format = QTextCharFormat()
        class_format.setForeground(QColor("#0000A0"))
        class_format.setFontWeight(QFont.Weight.Bold)
        self.highlighting_rules.append((QRegularExpression(r'\bclass\s+([A-Za-z_][A-Za-z0-9_]*)'), class_format))
        
    def highlightBlock(self, text):
        """高亮文本块"""
        for pattern, format in self.highlighting_rules:
            match_iterator = pattern.globalMatch(text)
            while match_iterator.hasNext():
                match = match_iterator.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), format)
        
        # 处理多行字符串
        self.setCurrentBlockState(0)
        
        # 处理三引号字符串
        triple_single = QRegularExpression(r"'''")
        triple_double = QRegularExpression(r'"""')
        
        start = 0
        if self.previousBlockState() != 1:
            start = triple_single.match(text).capturedStart()
            if start >= 0:
                self.setCurrentBlockState(1)
            else:
                start = triple_double.match(text).capturedStart()
                if start >= 0:
                    self.setCurrentBlockState(2)
        
        while start >= 0:
            if self.currentBlockState() == 1:
                end_match = triple_single.match(text, start + 3)
            else:
                end_match = triple_double.match(text, start + 3)
                
            if end_match.hasMatch():
                end = end_match.capturedEnd()
                length = end - start
            else:
                end = len(text)
                length = end - start
                self.setCurrentBlockState(0)
                
            string_format = QTextCharFormat()
            string_format.setForeground(QColor("#008000"))
            self.setFormat(start, length, string_format)
            
            if self.currentBlockState() == 0:
                if self.currentBlockState() == 1:
                    start = triple_single.match(text, end).capturedStart()
                else:
                    start = triple_double.match(text, end).capturedStart()
            else:
                break
