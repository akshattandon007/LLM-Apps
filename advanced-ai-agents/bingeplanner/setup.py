from setuptools import setup, find_packages

setup(
    name="bingeplanner",
    version="1.0.0",
    description="Multi-Agent Watch Party Coordinator — coordinate group TV watching across different paces",
    packages=find_packages(),
    python_requires=">=3.10",
    entry_points={
        "console_scripts": [
            "bingeplanner=bingeplanner.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
    ],
)
