#!/usr/bin/env python3
"""Start the local Method 1 foundation."""

from method1.config import load_settings
from method1.server import serve


if __name__ == "__main__":
    serve(load_settings())
