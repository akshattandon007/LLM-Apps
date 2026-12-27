from setuptools import find_packages, setup

setup(
    name="manualmate",
    version="1.0.0",
    description="RAG for home appliance manuals — ask questions about your manuals",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "click>=8.1.8,
        "openai>=1.58.1,
        "numpy>=2.5.5,
        "pypdf>=5.1.0,
        "python-dotenv>=1.1.0,
        "rich>=15.0.0,
    ],
)
