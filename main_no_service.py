import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QListWidget, QFileDialog, QMessageBox, QSplitter, QProgressBar
)
from PyQt5.QtCore import Qt
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtGui import QFont
from google.oauth2 import service_account
from io import BytesIO

from process import ProcessingThread  


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CutPDF")
        self.resize(1000, 700)
        self.generated_files = []
        self.default_prompt_file = os.path.join(os.path.dirname(__file__), "prompt.txt")
        self.init_ui()
        self.setup_credentials()
    def setup_credentials(self):
        """Thiết lập thông tin xác thực Google Cloud từ biến môi trường."""
        try:
            'config trong file env'
            service_account_data = {
              
            }
            self.credentials = service_account.Credentials.from_service_account_info(
                service_account_data,
                scopes=[]
            )
            self.project_id = ""
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể tải thông tin xác thực: {str(e)}")
            self.process_button.setEnabled(False)

    def init_ui(self):
        font = QFont("Arial", 10)
        self.new_window_btn = QPushButton("Mở cửa sổ mới")
        self.new_window_btn.setFixedSize(120, 30)
        self.new_window_btn.clicked.connect(self.open_new_window)
        # Chọn thư mục PDF
        self.pdf_label = QLabel("Chưa chọn file PDF")
        self.pdf_label.setFont(font)
        self.pdf_label.setFixedHeight(30)
        self.pdf_label.setStyleSheet("border: 1px solid black; padding: 3px;")
        self.pdf_button = QPushButton("Chọn file PDF")
        self.pdf_button.setFixedSize(120, 30)
        self.pdf_button.clicked.connect(self.select_pdf)

        pdf_layout = QHBoxLayout()
        pdf_layout.addWidget(self.pdf_label)
        pdf_layout.addWidget(self.pdf_button)

        # Chọn file Prompt
        self.prompt_label = QLabel("Chưa chọn file prompt")
        self.prompt_label.setFont(font)
        self.prompt_label.setFixedHeight(30)
        self.prompt_label.setStyleSheet("border: 1px solid black; padding: 3px;")
        self.prompt_button = QPushButton("Chọn Prompt")
        self.prompt_button.setFixedSize(120, 30)
        self.prompt_button.clicked.connect(self.select_prompt)
        self.edit_prompt_button = QPushButton("Sửa Prompt")
        self.edit_prompt_button.setFixedSize(120, 30)
        self.edit_prompt_button.clicked.connect(self.edit_prompt)

        # Set default prompt file if it exists
        if os.path.isfile(self.default_prompt_file):
            self.prompt_label.setText(self.default_prompt_file)
        else:
            self.prompt_label.setText("prompt_Gen.txt không tìm thấy trong thư mục hiện tại")

        prompt_layout = QHBoxLayout()
        prompt_layout.addWidget(self.prompt_label)
        prompt_layout.addWidget(self.prompt_button)
        prompt_layout.addWidget(self.edit_prompt_button)

        # Nút xử lý
        self.process_button = QPushButton("Bắt đầu xử lý")
        self.process_button.setFont(font)
        self.process_button.setFixedHeight(40)
        self.process_button.clicked.connect(self.process_files)
        self.process_button.setStyleSheet("border: 1px solid black;")

        # Thanh tiến độ và nhãn trạng thái
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_label = QLabel("Sẵn sàng")
        self.status_label.setFont(font)

        process_layout = QVBoxLayout()
        process_layout.addWidget(self.process_button)
        process_layout.addWidget(self.progress_bar)
        process_layout.addWidget(self.status_label)

        # Trình xem DOCX và danh sách
        self.docx_viewer = QWebEngineView()
        self.docx_viewer.setFont(font)
        self.docx_viewer.setStyleSheet("border: 1px solid black; padding: 5px;")
        self.docx_list = QListWidget()
        self.docx_list.setFont(font)
        self.docx_list.setFixedWidth(220)
        self.docx_list.setFixedHeight(500)

        # Splitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.docx_viewer)
        splitter.addWidget(self.docx_list)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)

        # Bố cục chính
        main_layout = QVBoxLayout()
        main_layout.addLayout(pdf_layout)
        main_layout.addLayout(prompt_layout)
        main_layout.addLayout(process_layout)
        main_layout.addWidget(splitter)
        main_layout.addWidget(self.new_window_btn)

        self.setLayout(main_layout)

    def select_pdf(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file PDF", "", "PDF Files (*.pdf)")
        if file_path:
            self.pdf_label.setText(file_path)

    def select_prompt(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file prompt.", "", "Text Files (*.txt)")
        if file_path:
            self.prompt_label.setText(file_path)

    def edit_prompt(self):
        prompt_path = self.prompt_label.text()
        if os.path.isfile(prompt_path):
            os.system(f'notepad "{prompt_path}"')
        else:
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file prompt.txt trước.")

    def process_files(self):
        pdf_file = self.pdf_label.text()
        prompt_path = self.prompt_label.text()

        if not os.path.isfile(pdf_file) or pdf_file == "Chưa chọn file PDF":
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file PDF.")
            return
        if not os.path.isfile(prompt_path) or prompt_path == "Chưa chọn file prompt":
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file prompt.txt.")
            return

        # Hủy luồng cũ nếu có
        if hasattr(self, 'thread') and self.thread is not None:
            try:
                self.thread.quit()
                self.thread.wait()
            except Exception:
                pass
            self.thread = None  # Xóa tham chiếu cũ

        # Vô hiệu hóa giao diện
        self.process_button.setEnabled(False)
        self.pdf_button.setEnabled(False)
        self.prompt_button.setEnabled(False)
        self.edit_prompt_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Đang xử lý...")

        # Tạo luồng mới hoàn toàn
        self.thread = ProcessingThread(pdf_file, prompt_path , self.project_id, self.credentials)
        self.thread.progress.connect(self.update_status)
        self.thread.error.connect(self.show_error)
        self.thread.finished.connect(self.processing_finished)
        self.thread.start()

    def update_status(self, message, percent):
        self.status_label.setText(message)
        self.progress_bar.setValue(percent)

    def show_error(self, message):
        QMessageBox.critical(self, "Lỗi", message)
        self.status_label.setText("Lỗi xảy ra")
        self.progress_bar.setVisible(False)
        self.process_button.setEnabled(True)
        self.pdf_button.setEnabled(True)
        self.prompt_button.setEnabled(True)
        self.edit_prompt_button.setEnabled(True)

    def processing_finished(self, generated_files):
        self.generated_files = generated_files
        self.docx_list.clear()
        for fname in generated_files:
            self.docx_list.addItem(os.path.basename(fname))
        self.status_label.setText("Hoàn tất xử lý")
        self.progress_bar.setValue(100)
        self.progress_bar.setVisible(False)
        self.process_button.setEnabled(True)
        self.pdf_button.setEnabled(True)
        self.prompt_button.setEnabled(True)
        self.edit_prompt_button.setEnabled(True)
        if generated_files:
            self.docx_list.setCurrentRow(0)
    def open_new_window(self):
    # Tạo cửa sổ mới và giữ tham chiếu ở biến toàn cục
        if not hasattr(self, 'other_windows'):
            self.other_windows = []
        new_win = MainWindow()
        new_win.show()
        self.other_windows.append(new_win)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())