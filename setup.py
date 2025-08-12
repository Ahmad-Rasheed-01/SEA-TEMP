#!/usr/bin/env python3

from setuptools import setup, find_packages
import os
import sys

# Import VERSION directly since we're inside the SEA directory
from __init__ import VERSION

setup(
    name="sea",
    version=VERSION,
    description="System Evidence Aggregator - A Linux investigation triage tool",
    author="Linux Investigation Triage Environment Team",
    author_email="example@example.com",
    url="https://github.com/yourusername/sea",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "PyQt5>=5.15.0",
        "pathlib>=1.0.0",
    ],
    entry_points={
        'console_scripts': [
            'sea=main:main',
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: X11 Applications :: Qt",
        "Intended Audience :: Information Technology",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Topic :: Security",
    ],
    python_requires='>=3.6',
)