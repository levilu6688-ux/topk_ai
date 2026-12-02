#!/usr/bin/env python3
# -*- coding: UTF-8 -*-
import logging
import os
import sys
from compat import colorlog

class Logger(object):
    level_relation = {
        'debug': logging.DEBUG,
        'info': logging.INFO,
        'warning': logging.WARNING,
        'error': logging.ERROR,
        'critical': logging.CRITICAL
    }

    log_colors_config = {
        'DEBUG': 'cyan',
        'INFO': 'green',
        'WARNING': 'yellow',
        'ERROR': 'red',
        'CRITICAL': 'blue'
    }

    console_format = '%(log_color)s%(asctime)s %(filename)s [line:%(lineno)d] [%(levelname)s]: %(message)s'
    file_format = '%(asctime)s %(filename)s [line:%(lineno)d] [%(levelname)s]: %(message)s'
    data_format = '%m-%d %H:%M:%S'

    def __init__(self, filedir, filename, filemode='a', level='debug'):
        self.logger = logging.getLogger(filename)
        self.logger.handlers.clear()
        if colorlog is None:
            console_formatter = logging.Formatter(
                self.file_format,
                datefmt=self.data_format
            )
        else:
            console_formatter = colorlog.ColoredFormatter(
                self.console_format,
                datefmt=self.data_format,
                log_colors=self.log_colors_config
            )
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        file_formatter = logging.Formatter(
            self.file_format,
            datefmt=self.data_format
        )
        file_handler = logging.FileHandler(
            filename=f"{filedir}/{filename}",
            mode=filemode,
            encoding="utf-8"
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
        self.logger.setLevel(self.level_relation[level])
