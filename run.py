from app import create_app
# 文件监控已废除，只保留手工上传方式
# from app.file_watcher import start_file_watcher
# import threading

app = create_app()

if __name__ == '__main__':
    # 文件监控已废除，只保留手工上传方式
    # watcher = start_file_watcher(app)

    # 启动Web服务
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    # finally:
    #     watcher.stop()
    except KeyboardInterrupt:
        pass
