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
        "sentence-transformers>=2.2.0",
        "chromadb>=0.4.0",
        "rich>=13.0.0",
        "pyyaml>=6.0",
    ],
    extras_require={
        "openai": ["openai>=1.0.0"],
    },
)
