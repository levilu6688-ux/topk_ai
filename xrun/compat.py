#!/usr/bin/env python3
# -*- coding: UTF-8 -*-

"""Optional UI dependencies with standard-library fallbacks."""


class _NoColor:
    def __getattr__(self, _name):
        return ""


try:
    from colorama import Fore, Style
except ImportError:
    Fore = _NoColor()
    Style = _NoColor()


try:
    import colorlog
except ImportError:
    colorlog = None


try:
    from tqdm import tqdm
except ImportError:
    class _Progress:
        def __init__(self, total=None, **_kwargs):
            self.total = total

        def update(self, _amount=1):
            return None

        def close(self):
            return None

    def tqdm(*_args, **kwargs):
        return _Progress(**kwargs)
