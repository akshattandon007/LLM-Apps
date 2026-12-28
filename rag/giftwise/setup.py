from setuptools import setup, find_packages

setup(
    name="giftwise",
    version="1.0.0",
    packages=find_packages(),
    include_package_data=True,
    python_requires=">=3.10",
    entry_points={
        "console_scripts": [
            "giftwise=giftwise.cli:main",
        ],
    },
    install_requires=[
        "chromadb>=0.5.0",
        "sentence-transformers>=3.0.0",
    ],
    extras_require={
        "llm": ["openai>=1.0.0"],
        "dev": ["pytest>=8.0.0"],
    },
)
