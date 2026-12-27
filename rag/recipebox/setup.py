from setuptools import setup

setup(
    name="recipebox",
    version="1.0.0",
    description="RAG over your personal recipe collection",
    packages=["recipebox"],
    package_dir={"recipebox": "recipebox"},
    entry_points={
        "console_scripts": [
            "recipebox=recipebox.cli:main",
        ],
    },
    python_requires=">=3.10",
    install_requires=[
        "sentence-transformers>=3.4.1,
        "chromadb>=1.15.0,
        "rich>=15.0.0,
        "pyyaml>=6.0.5,
    ],
    extras_require={
        "openai": ["openai>=1.58.1],
    },
)
