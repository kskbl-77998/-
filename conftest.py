# -*- coding: utf-8 -*-
"""pytest 根配置：把仓库根目录放进 sys.path。

这样在仓库任意位置执行 `pytest`，测试里都能 `from src.core.xxx import ...`，
不用额外安装本仓库或设置 PYTHONPATH。

负责人：李昆鹏
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
