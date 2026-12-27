from setuptools import find_packages, setup

setup(
    name="pillwise",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "sentence-transformers>=3.4.1,
        "faiss-cpu>=1.10.0,
        "requests>=2.34.2,
        "numpy>=2.5.5,
        "scikit-learn>=1.6.1,
    ],
    entry_points={
        "console_scripts": [
            "pillwise=pillwise.cli:main",
        ],
    },
    python_requires=">=3.9",
)
