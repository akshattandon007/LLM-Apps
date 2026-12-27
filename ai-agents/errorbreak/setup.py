"""errorbreak — Screenshot your error, get plain-English fix steps."""

from pathlib import Path

from setuptools import find_packages, setup

setup(
    name="errorbreak",
    version="0.1.0",
    description="Screenshot an error message and get a plain-English explanation with fix steps.",
    long_description=(Path(__file__).parent / "README.md").read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    author="AI Hub Daily",
    url="https://github.com/akshattandon007/LLM-Apps",
    packages=find_packages(),
    install_requires=[
        "httpx>=0.27.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-httpx>=0.30.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "errorbreak=errorbreak.cli:main",
        ],
    },
    python_requires=">=3.10",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
    ],
)
