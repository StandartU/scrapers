import scrapy.utils.log as log

from app.qt.main_window import main

log.log_scrapy_info = lambda settings: None

if __name__ == "__main__":
    main()