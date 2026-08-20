import sys
import json
import os
import re
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
                             QLineEdit, QPushButton, QListWidget, QListWidgetItem, QMessageBox, QLabel)
from PyQt6.QtGui import QClipboard, QFont
from PyQt6.QtCore import Qt

# 使用脚本所在目录的绝对路径
JSON_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guncode.json")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("三角洲改枪码保存工具")
        self.resize(850, 550)

        # 数据存储 - 现在存储字典列表: [{"code": "xxx", "tags": ["标签1", "标签2"]}, ...]
        self.code_list = []
        self.load_json()

        # 中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # 顶部输入行布局
        top_layout = QHBoxLayout()

        # 输入框
        self.edit_input = QLineEdit()
        self.edit_input.setPlaceholderText("改枪码: 标签1 标签2 (多个改枪码用 | 分隔)")
        self.edit_input.setMinimumHeight(50)
        self._set_font(self.edit_input, +4)
        top_layout.addWidget(self.edit_input)

        # 保存按钮
        self.btn_save = QPushButton("保存")
        self.btn_save.setFixedSize(120, 50)
        self._set_font(self.btn_save, +4, bold=True)
        top_layout.addWidget(self.btn_save)

        main_layout.addLayout(top_layout)

        # 列表控件
        self.list_widget = QListWidget()
        main_layout.addWidget(self.list_widget)

        # 绑定信号
        self.btn_save.clicked.connect(self.on_save)
        self.list_widget.itemClicked.connect(self.on_item_click)

        self.refresh_ui()

    def _set_font(self, widget, size_delta=0, bold=False):
        """设置字体，增加指定大小并可选设置加粗"""
        font = widget.font()
        font.setPointSize(font.pointSize() + size_delta)
        if bold:
            font.setBold(True)
        widget.setFont(font)

    def load_json(self):
        """从JSON文件加载改枪码，不存在或加载失败初始化为空列表"""
        if not os.path.exists(JSON_FILE):
            self.code_list = []
            return
        try:
            with open(JSON_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            # 兼容旧格式：如果是纯字符串列表，转换为新格式
            if data and isinstance(data[0], str):
                self.code_list = [{"code": item, "tags": []} for item in data]
            else:
                self.code_list = data
        except (json.JSONDecodeError, OSError):
            self.code_list = []

    def save_json(self):
        """使用原子操作保存JSON文件，避免崩溃导致数据损坏"""
        temp_file = JSON_FILE + ".tmp"
        try:
            # 先写入临时文件
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(self.code_list, f, ensure_ascii=False, indent=2)
            # 替换原文件（原子操作）
            if os.path.exists(JSON_FILE):
                os.replace(temp_file, JSON_FILE)
            else:
                os.rename(temp_file, JSON_FILE)
        except (OSError, IOError) as e:
            QMessageBox.warning(self, "错误", f"保存失败：{str(e)}")
            # 清理临时文件
            if os.path.exists(temp_file):
                os.remove(temp_file)

    def refresh_ui(self):
        """刷新列表UI，每一行显示改枪码、标签和删除按钮"""
        self.list_widget.clear()
        for idx, item_data in enumerate(self.code_list):
            # 兼容新旧数据格式
            if isinstance(item_data, str):
                item_data = {"code": item_data, "tags": []}
                self.code_list[idx] = item_data

            item = QListWidgetItem()
            widget_row = QWidget()
            row_layout = QHBoxLayout(widget_row)
            row_layout.setContentsMargins(8, 8, 8, 8)

            # 将完整code存在item中，点击时复制（setText 但设置透明文字颜色避免重复显示）
            full_code = item_data.get("code", "")
            tags = item_data.get("tags", [])
            item.setText(full_code)

            # 隐藏 item 本身文字，因为我们用自定义 widget 显示了，避免重复
            font = item.font()
            font.setStrikeOut(False)
            item.setForeground(Qt.GlobalColor.transparent)

            # 左侧区域：改枪码 + 标签在同一行
            content_widget = QWidget()
            content_layout = QHBoxLayout(content_widget)
            content_layout.setContentsMargins(0, 0, 0, 0)
            content_layout.setSpacing(10)

            # 显示完整改枪码名称
            name_label = QLabel(full_code)
            name_label.setStyleSheet("color: #222222;")
            self._set_font(name_label, +2)
            content_layout.addWidget(name_label)

            # 标签区域（属性标签）在名称右侧
            if tags and any(tag.strip() for tag in tags):
                tags_widget = QWidget()
                tags_layout = QHBoxLayout(tags_widget)
                tags_layout.setContentsMargins(0, 0, 0, 0)
                tags_layout.setSpacing(6)
                for tag in tags:
                    if tag.strip():
                        tag_label = QLabel(f" {tag.strip()} ")
                        tag_label.setStyleSheet("""
                            QLabel {
                                background-color: #d0e8f0;
                                border-radius: 4px;
                                padding: 2px 8px;
                                font-size: 12px;
                                color: #225577;
                            }
                        """)
                        tags_layout.addWidget(tag_label)
                content_layout.addWidget(tags_widget)

            row_layout.addWidget(content_widget)

            # 删除按钮
            btn_del = QPushButton("删除")
            btn_del.setFixedSize(80, 36)
            self._set_font(btn_del, +1, bold=True)
            # lambda捕获索引
            btn_del.clicked.connect(lambda checked, i=idx: self.on_delete(i))

            row_layout.addStretch(1)
            row_layout.addWidget(btn_del)

            # 设置item字体
            font = item.font()
            font.setPointSize(font.pointSize() + 1)
            item.setFont(font)

            item.setSizeHint(widget_row.sizeHint())
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, widget_row)

    def on_save(self):
        """保存按钮事件：解析输入，支持标签，添加到列表"""
        text = self.edit_input.text().strip()
        if not text:
            QMessageBox.information(self, "提示", "请输入改枪码！")
            return

        # 使用 | 分隔多个改枪码项
        entries = [entry.strip() for entry in re.split(r'[|\/\\.,，、。]', text) if entry.strip()]
        if not entries:
            QMessageBox.information(self, "提示", "没有有效的改枪码！")
            return

        added_count = 0
        for entry in entries:
            # 将每个条目按空白分割，完整改枪码包含 '-'，后面跟着标签
            # 格式: "PTR-32突击步枪-编码 价格55W 后坐力45"
            parts = entry.split()
            if not parts:
                continue
            # 收集标签：改枪码本身不含空格，是一个完整片段（包含多个'-'），空格之后全都是标签
            # 格式: "PTR-32突击步枪-全面战场-6EIAKTC02U9HU6AC38CQJ 价格55W 后座88"
            # 改枪码始终是第一个空格分隔的片段，剩下所有部分都是标签
            code = parts[0]
            tags = parts[1:]

            # 检查是否重复
            duplicate = any(item.get("code", "") == code for item in self.code_list)
            if not duplicate:
                self.code_list.append({"code": code, "tags": tags})
                added_count += 1

        self.save_json()
        self.refresh_ui()
        self.edit_input.clear()

        if added_count == 0:
            QMessageBox.information(self, "提示", "没有添加任何改枪码，全部都是重复的。")
        elif added_count > 1:
            QMessageBox.information(self, "成功", f"已保存 {added_count} 个改枪码！")

    def on_item_click(self, item: QListWidgetItem):
        """点击列表项，复制改枪码到剪贴板"""
        code = item.text()
        clipboard = QApplication.clipboard()
        clipboard.setText(code)
        QMessageBox.information(self, "复制成功", "改枪码已复制到剪贴板！")

    def on_delete(self, index):
        """删除指定索引，弹出确认对话框"""
        if 0 <= index < len(self.code_list):
            item_data = self.code_list[index]
            code_text = item_data.get("code", str(item_data)) if isinstance(item_data, dict) else item_data
            tags = item_data.get("tags", []) if isinstance(item_data, dict) else []

            # 构建确认消息
            msg = f"确定要删除这个改枪码吗？\n\n{code_text}"
            if tags:
                msg += f"\n标签: {' '.join(tags)}"

            reply = QMessageBox.question(
                self, "确认删除", msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                del self.code_list[index]
                self.save_json()
                self.refresh_ui()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
