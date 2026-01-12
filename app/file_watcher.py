import os
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from app.invoice_parser import process_invoice_file, mark_invoice_as_deleted
from app.models import db
from app import create_app

class InvoiceFileHandler(FileSystemEventHandler):
    """发票文件事件处理器"""

    def __init__(self, app):
        self.app = app
        self.processed_files = set()

    def on_created(self, event):
        """当有新文件创建时"""
        if event.is_directory:
            return

        file_path = event.src_path
        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext in ['.pdf', '.ofd']:
            # 等待文件完全写入
            time.sleep(1)

            print(f"检测到新发票文件: {file_path}")

            with self.app.app_context():
                try:
                    invoice = process_invoice_file(file_path, db.session)
                    if invoice:
                        print(f"成功解析发票: {invoice.invoice_number}")
                    else:
                        print(f"解析发票失败: {file_path}")
                except Exception as e:
                    print(f"处理发票文件时出错: {e}")

    def on_deleted(self, event):
        """当有文件被删除时"""
        if event.is_directory:
            return

        file_path = event.src_path
        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext in ['.pdf', '.ofd']:
            print(f"检测到发票文件删除: {file_path}")

            with self.app.app_context():
                try:
                    mark_invoice_as_deleted(file_path, db.session)
                    print(f"已标记发票为已删除状态")
                except Exception as e:
                    print(f"标记发票删除状态时出错: {e}")


class InvoiceFileWatcher:
    """发票文件监控器"""

    def __init__(self, watch_path, app):
        self.watch_path = watch_path
        self.app = app
        self.observer = None
        self.handler = None

    def start(self):
        """启动文件监控"""
        self.handler = InvoiceFileHandler(self.app)
        self.observer = Observer()
        self.observer.schedule(self.handler, self.watch_path, recursive=False)
        self.observer.start()
        print(f"文件监控已启动，监控目录: {self.watch_path}")

    def stop(self):
        """停止文件监控"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            print("文件监控已停止")

    def scan_existing_files(self):
        """扫描已存在的文件"""
        print(f"扫描现有文件: {self.watch_path}")

        with self.app.app_context():
            for file_name in os.listdir(self.watch_path):
                file_path = os.path.join(self.watch_path, file_name)
                file_ext = os.path.splitext(file_path)[1].lower()

                if os.path.isfile(file_path) and file_ext in ['.pdf', '.ofd']:
                    # 检查数据库中是否已存在
                    from app.models import Invoice
                    existing = Invoice.query.filter_by(file_path=file_path).first()

                    if not existing:
                        print(f"处理现有文件: {file_path}")
                        try:
                            invoice = process_invoice_file(file_path, db.session)
                            if invoice:
                                print(f"成功解析发票: {invoice.invoice_number}")
                        except Exception as e:
                            print(f"处理现有文件时出错: {e}")


def start_file_watcher(app):
    """启动文件监控服务"""
    from app.config import Config

    watch_path = Config.INVOICE_DIR
    watcher = InvoiceFileWatcher(watch_path, app)

    # 先扫描已有文件
    watcher.scan_existing_files()

    # 再启动监控
    watcher.start()

    return watcher
