import subprocess
import sys
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from scrapy.settings import Settings

import app.callfilter.settings as s
from app.converter import convert
from app.utils import read_lines


class Window(QWidget):
    def __init__(self):
        super().__init__()

        self.settings = Settings()

        for k in dir(s):
            if k.isupper():
                self.settings.set(k, getattr(s, k))
        self.init_layout()

    def init_layout(self):
        self.setWindowTitle("callfilter.app parsingmaster")
        self.selected_file = None
    
        self.layout = QVBoxLayout()

        self.label = QLabel("Файл не выбран")
        self.layout.addWidget(self.label)

        self.btn_select = QPushButton("Выбрать загрузочный файл")
        self.btn_select.clicked.connect(self.open_file)
        self.layout.addWidget(self.btn_select)

        self.btn_output = QPushButton("Открыть папку с результатами")
        self.btn_output.clicked.connect(self.open_output)
        self.layout.addWidget(self.btn_output)

        self.btn_start = QPushButton("Старт парсера")
        self.btn_start.clicked.connect(self.start_parser)
        self.layout.addWidget(self.btn_start)

        self.btn_stop = QPushButton("Остановка парсера")
        self.btn_stop.clicked.connect(self.stop_parser)
        self.btn_stop.setEnabled(False)
        self.layout.addWidget(self.btn_stop)

        self.progress = QProgressBar()
        self.layout.addWidget(self.progress)

        self.progress_label = QLabel("0 из 0 выполнено")
        self.layout.addWidget(self.progress_label)

        self.setLayout(self.layout)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_progress)

    def open_output(self):
        root_dir = Path.cwd()
        output_dir = root_dir / "output"
        output_dir.mkdir(exist_ok=True)
        subprocess.run(["explorer", str(output_dir)])

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите загрузочный файл",
            "",
            "Data files (*.xlsx *.csv *.txt)"
        )

        if not file_path:
            return

        allowed = {".xlsx", ".csv", ".txt"}
        ext = Path(file_path).suffix.lower()

        if ext not in allowed:
            QMessageBox.warning(
                self,
                "Ошибка",
                "Разрешены только файлы: .xlsx, .csv, .txt"
            )
            return

        self.selected_file = file_path
        self.label.setText(f"Выбран файл:\n{file_path}")
        lines = [line for line in read_lines(self.selected_file)]
        self.total = len(lines)
        self.progress.setRange(0, self.total)

    def start_parser(self):
        if not self.selected_file:
            self.label.setText("⚠ Сначала выберите файл")
            return
        
        self.processed = 0

        self.progress.setValue(0)
        self.progress_label.setText("Запуск...")

        self.feed = f"./data/callfilter_{datetime.now().strftime('%d.%m.%Y %H%M%S')}.json"

        self.start_parser_process()
        self.set_enable_buttons()

        self.timer.start(500)


    def set_enable_buttons(self):
        self.btn_start.setEnabled(not self.btn_start.isEnabled())
        self.btn_select.setEnabled(not self.btn_select.isEnabled())
        self.btn_stop.setEnabled(not self.btn_stop.isEnabled())


    def start_parser_process(self):
        self.process = subprocess.Popen(
            [
                "run_spider.exe",
                self.selected_file, # type: ignore
                self.feed
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        ) # type: ignore


    def stop_parser(self):
        if hasattr(self, "process") and self.process is not None and self.process.poll() is None:
            reply = QMessageBox.question(
                self,
                "Подтверждение остановки",
                "Процесс парсинга сейчас выполняется.\n\n"
                "Процесс будет остановлен без возможности продолжения.\n"
                "Продолжить?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if not reply == QMessageBox.StandardButton.Yes:
                return
            
            self.kill_process()
            self.set_enable_buttons()
            self.progress.setValue(0)
            self.progress_label.setText("Остановлено!")

    def on_finish(self):
        output = convert(self.feed)
        self.label.setText(f"Готово! Файл: {output}")

        self.set_enable_buttons()

        self.progress.setValue(self.total)
        self.progress_label.setText(
            f"{self.total} из {self.total} выполнено"
        )

        self.timer.stop()


    def on_progress(self):
        if not Path(self.feed).exists():
            return
        with open(self.feed, "r", encoding="utf-8") as f:
            count = sum(1 for _ in f) - 2
        count = max(0, count)

        self.processed = count
        self.progress.setValue(count)
        self.progress_label.setText(
            f"{self.processed} из {self.total} выполнено"
        )
        if self.processed == self.total:
            self.timer.stop()
            self.on_finish()


    def kill_process(self):
        if self.process and self.process.poll() is None:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(self.process.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
    
    
    def closeEvent(self, event):
        if hasattr(self, "process") and self.process is not None and self.process.poll() is None:
            reply = QMessageBox.question(
                self,
                "Подтверждение выхода",
                "Процесс парсинга сейчас выполняется.\n\n"
                "Если выйти, он будет остановлен без возможности продолжения.\n"
                "Вы действительно хотите выйти?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.kill_process()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def main():
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())