"""主窗口与应用启动。"""

from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QColor, QPalette, QAction, QKeySequence, QIcon
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QMessageBox, QFileDialog, QToolBar, QStatusBar, QDialog, QStyleFactory, QProgressBar, QToolTip
)
import sys
import os
from .ai import AIService, CodeGenerationThread
from .dialogs import AboutDialog, PromptInputDialog
from .editor import CodeEditor


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 窗口设置
        self.setWindowTitle("Follow Me")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置窗口图标（读取当前目录下的icon.ico）
        icon_path = os.path.join(os.path.dirname(__file__), "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        
        # 应用浅色主题
        self._apply_light_theme()
        
        # 初始化UI
        self._init_ui()
        
        # 状态变量
        self.current_file = None
        self.is_imitation_mode = False
        self.generation_thread = None
        
    def _apply_light_theme(self):
        """应用浅色主题"""
        QApplication.setStyle(QStyleFactory.create("Fusion"))
        
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#f5f5f5"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f0f0f0"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#e0e0e0"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
        palette.setColor(QPalette.ColorRole.Link, QColor("#0066cc"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#80cbc4"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        
        QApplication.setPalette(palette)
        
    def _init_ui(self):
        """初始化UI"""
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 创建临摹提示标签（独立显示当前行参考代码）
        self.imitation_hint_label = QLabel()
        self.imitation_hint_label.setStyleSheet("""
            QLabel {
                background-color: #f5f5f5;
                color: #888888;
                padding: 8px;
                font-family: 'Consolas', 'Monospace';
                font-size: 12px;
                border-bottom: 1px solid #e0e0e0;
            }
        """)
        self.imitation_hint_label.hide()
        main_layout.addWidget(self.imitation_hint_label)
        
        # 创建编辑器（必须在创建工具栏之前，因为工具栏需要用到self.editor）
        self.editor = CodeEditor(self)
        main_layout.addWidget(self.editor)
        
        # 创建工具栏
        self._create_toolbar()
        
        # 连接编辑器信号
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.imitation_completed.connect(self._on_imitation_completed)
        self.editor.request_force_newline.connect(self._show_force_newline_warning)
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
        
        # 添加提示标签
        self.hint_label = QLabel("提示: 按Ctrl+I开始临摹，Ctrl+S保存文件")
        self.status_bar.addPermanentWidget(self.hint_label)
        
    def _create_toolbar(self):
        """创建工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # 文件菜单
        file_menu = self.menuBar().addMenu("文件")
        
        # 新建文件
        new_action = QAction("新建", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self._new_file)
        file_menu.addAction(new_action)
        toolbar.addAction(new_action)
        
        # 打开文件
        open_action = QAction("打开", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_file)
        file_menu.addAction(open_action)
        toolbar.addAction(open_action)
        
        # 保存文件
        save_action = QAction("保存", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_file)
        file_menu.addAction(save_action)
        toolbar.addAction(save_action)
        
        # 另存为
        save_as_action = QAction("另存为", self)
        save_as_action.triggered.connect(self._save_file_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction("退出", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        toolbar.addSeparator()
        
        # 编辑菜单
        edit_menu = self.menuBar().addMenu("编辑")
        
        # 撤销
        undo_action = QAction("撤销", self)
        undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        undo_action.triggered.connect(self.editor.undo)
        edit_menu.addAction(undo_action)
        
        # 重做
        redo_action = QAction("重做", self)
        redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        redo_action.triggered.connect(self.editor.redo)
        edit_menu.addAction(redo_action)
        
        edit_menu.addSeparator()
        
        # 复制
        copy_action = QAction("复制", self)
        copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        copy_action.triggered.connect(self.editor.copy)
        edit_menu.addAction(copy_action)
        
        # 剪切
        cut_action = QAction("剪切", self)
        cut_action.setShortcut(QKeySequence.StandardKey.Cut)
        cut_action.triggered.connect(self.editor.cut)
        edit_menu.addAction(cut_action)
        
        # 粘贴
        paste_action = QAction("粘贴", self)
        paste_action.setShortcut(QKeySequence.StandardKey.Paste)
        paste_action.triggered.connect(self.editor.paste)
        edit_menu.addAction(paste_action)
        
        toolbar.addSeparator()
        
        # 临摹模式菜单
        imitation_menu = self.menuBar().addMenu("临摹模式")
        
        # 开始临摹
        start_imitation_action = QAction("开始临摹", self)
        start_imitation_action.setShortcut("Ctrl+I")
        start_imitation_action.triggered.connect(self._start_imitation)
        imitation_menu.addAction(start_imitation_action)
        toolbar.addAction(start_imitation_action)
        
        # 从文件导入临摹代码
        import_imitation_action = QAction("从文件导入临摹", self)
        import_imitation_action.setShortcut("Ctrl+Shift+O")
        import_imitation_action.triggered.connect(self._import_imitation)
        imitation_menu.addAction(import_imitation_action)
        
        # 退出临摹
        exit_imitation_action = QAction("退出临摹", self)
        exit_imitation_action.setShortcut("Ctrl+Shift+I")
        exit_imitation_action.triggered.connect(self._exit_imitation)
        imitation_menu.addAction(exit_imitation_action)
        toolbar.addAction(exit_imitation_action)
        
    def _new_file(self):
        """新建文件"""
        if self._check_save():
            self.editor.clear()
            self.current_file = None
            self.status_label.setText("新建文件")
            
    def _open_file(self):
        """打开文件"""
        if self._check_save():
            file_path, _ = QFileDialog.getOpenFileName(
                self, "打开文件", "", "Python文件 (*.py);;所有文件 (*.*)"
            )
            
            if file_path:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        
                    self.editor.setPlainText(content)
                    self.current_file = file_path
                    self.status_label.setText(f"已打开: {os.path.basename(file_path)}")
                    
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"无法打开文件: {str(e)}")
                    
    def _save_file(self) -> bool:
        """保存文件"""
        if self.current_file:
            return self._save_to_file(self.current_file)
        else:
            return self._save_file_as()
            
    def _save_file_as(self) -> bool:
        """另存为"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存文件", "", "Python文件 (*.py);;所有文件 (*.*)"
        )
        
        if not file_path:
            return False
        
        if not file_path.endswith('.py'):
            file_path += '.py'
            
        success = self._save_to_file(file_path)
        if success:
            self.current_file = file_path
        return success
            
    def _save_to_file(self, file_path: str) -> bool:
        """保存到文件"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(self.editor.toPlainText())
                
            self.status_label.setText(f"已保存: {os.path.basename(file_path)}")
            return True
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法保存文件: {str(e)}")
            return False
            
    def _check_save(self) -> bool:
        """检查是否需要保存"""
        if self.editor.document().isModified():
            reply = QMessageBox.question(
                self, "保存更改", 
                "文档已更改，是否保存？",
                QMessageBox.StandardButton.Yes | 
                QMessageBox.StandardButton.No | 
                QMessageBox.StandardButton.Cancel
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                return self._save_file()
            elif reply == QMessageBox.StandardButton.No:
                return True
            else:
                return False
                
        return True
    
    def _import_imitation(self):
        """从文件导入临摹代码"""
        if self.is_imitation_mode:
            QMessageBox.warning(self, "警告", "已经在临摹模式中！")
            return
        
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择代码文件", "", 
            "Python文件 (*.py);;所有文件 (*.*)"
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()
            
            if not code.strip():
                QMessageBox.warning(self, "警告", "文件内容为空！")
                return
            
            # 进入临摹模式
            self.editor.enter_imitation_mode(code)
            self.is_imitation_mode = True
            self.status_label.setText("临摹模式（从文件导入）")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法读取文件: {str(e)}")
        
    def _start_imitation(self):
        """开始临摹模式"""
        if self.is_imitation_mode:
            QMessageBox.warning(self, "警告", "已经在临摹模式中！")
            return
            
        # 获取用户需求（使用自定义对话框）
        dialog = PromptInputDialog(self)
        result = dialog.exec()
        
        if result != QDialog.DialogCode.Accepted:
            return
            
        text = dialog.get_text()
        if not text.strip():
            return
            
        # 显示生成中提示
        self.status_label.setText("正在通过AI生成代码，请稍候...")
        QApplication.processEvents()
        
        # 创建进度对话框
        progress_dialog = QDialog(self)
        progress_dialog.setWindowTitle("正在生成代码")
        progress_dialog.setModal(True)
        progress_dialog.setFixedSize(300, 100)
        
        layout = QVBoxLayout(progress_dialog)
        layout.addWidget(QLabel("正在生成代码，这可能需要几秒钟..."))
        
        progress_bar = QProgressBar()
        progress_bar.setRange(0, 0)  # 无限滚动
        layout.addWidget(progress_bar)
        
        progress_dialog.show()
        QApplication.processEvents()
        
        # 创建并启动生成线程
        self.generation_thread = CodeGenerationThread(text.strip())
        self.generation_thread.generation_finished.connect(
            lambda code: self._on_code_generated(code, progress_dialog)
        )
        self.generation_thread.generation_error.connect(
            lambda error: self._on_generation_error(error, progress_dialog)
        )
        self.generation_thread.start()
        
    def _on_code_generated(self, code: str, progress_dialog):
        """代码生成完成"""
        progress_dialog.close()
        
        if code.startswith("# 错误") or code.startswith("# API"):
            QMessageBox.warning(self, "生成失败", 
                              f"代码生成失败：\n{code[:200]}...")
            self.status_label.setText("代码生成失败")
        else:
            # 进入临摹模式
            self.editor.enter_imitation_mode(code)
            self.is_imitation_mode = True
            self.status_label.setText("临摹模式已启动 - 请逐行输入代码")
            
            # 显示提示
            QMessageBox.information(self, "开始临摹", 
                                  "已进入临摹模式！\n\n"
                                  "操作说明：\n"
                                  "1. 灰色文字是AI生成的模板代码\n"
                                  "2. 请在当前行输入代码\n"
                                  "3. 输入正确后按回车进入下一行\n"
                                  "4. 输入错误时按两次回车可强制换行\n"
                                  "5. 错误代码会显示为红色")
            
    def _on_generation_error(self, error: str, progress_dialog):
        """代码生成错误"""
        progress_dialog.close()
        QMessageBox.critical(self, "生成错误", 
                           f"代码生成过程中发生错误：\n{error}")
        self.status_label.setText("代码生成错误")
        
    def _exit_imitation(self):
        """退出临摹模式"""
        if self.is_imitation_mode:
            reply = QMessageBox.question(
                self, "退出临摹", 
                "确定要退出临摹模式吗？\n所有待临摹代码将被清除。",
                QMessageBox.StandardButton.Yes | 
                QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.editor.exit_imitation_mode()
                self.is_imitation_mode = False
                self.status_label.setText("已退出临摹模式")
                
    def _show_force_newline_warning(self, line: int, user_text: str, template_text: str):
        """显示强制换行警告"""
        # 在光标位置显示工具提示
        cursor = self.editor.textCursor()
        rect = self.editor.cursorRect(cursor)
        global_pos = self.editor.mapToGlobal(rect.bottomLeft())
        
        QToolTip.showText(
            global_pos,
            "⚠️ 与目标行不一致\n再次按下回车将强制换行（错误将标红）",
            self.editor,
            QRect(),
            2000
        )
        
    def _on_text_changed(self):
        """文本变化时的处理"""
        if not self.is_imitation_mode:
            # 更新状态栏显示修改状态
            if self.editor.document().isModified():
                filename = os.path.basename(self.current_file) if self.current_file else "未命名"
                self.status_label.setText(f"{filename} * (已修改)")
            else:
                filename = os.path.basename(self.current_file) if self.current_file else "未命名"
                self.status_label.setText(filename)
                
    def _on_imitation_completed(self, completed=False):
        """临摹完成时的处理"""
        self.is_imitation_mode = False
        self.status_label.setText("临摹完成！")
        
        # 只有完成所有代码时才显示恭喜信息
        if completed:
            QMessageBox.information(self, "完成", "恭喜！你已经完成了所有代码的临摹。")
        
    def closeEvent(self, event):
        """关闭事件"""
        if self._check_save():
            event.accept()
        else:
            event.ignore()


class CodeImitationApp:
    """应用程序主类"""
    
    @staticmethod
    def run():
        """运行应用程序"""
        # 创建应用
        app = QApplication(sys.argv)
        app.setApplicationName("Follow Me")

        # 设置应用程序样式
        app.setStyle("Fusion")
        
        # 创建主窗口
        window = MainWindow()
        
        # 添加关于菜单
        help_menu = window.menuBar().addMenu("帮助")
        about_action = help_menu.addAction("关于")
        about_action.triggered.connect(lambda: AboutDialog(window).exec())
        
        # 显示窗口
        window.show()
        
        # 运行应用
        sys.exit(app.exec())
