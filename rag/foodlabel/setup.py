from setuptools import setup, find_packages

setup(
    name="foodlabel",
    version="0.1.0",
    description="RAG-powered food ingredient & nutrition lookup using USDA FoodData Central",
    packages=find_packages(),
    install_requires=[
        "httpx>=0.27.0",
        "sentence-transformers>=2.2.0",
        "numpy>=1.24.0",
    ],
    entry_points={
        "console_scripts": [
            "foodlabel=foodlabel.cli:main",
        ],
    },
    python_requires=">=3.10",
)
