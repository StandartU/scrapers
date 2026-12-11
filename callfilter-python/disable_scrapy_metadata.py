
import inspect

import scrapy.utils.log as log
import scrapy.utils.misc as misc
import scrapy.utils.ossignal as sig

sig.install_shutdown_handlers = lambda *a, **k: None
log.log_scrapy_info = lambda settings: None

misc.warn_on_generator_with_return_value = lambda *a, **k: None
inspect.getsource = lambda *a, **k: ""
inspect.getsourcelines = lambda *a, **k: ([], 0)