from setuptools import find_packages, setup

setup(
    name="billsage",
    version="1.0.0",
    description="Multi-agent bill optimizer — save hundreds on recurring bills",
    packages=find_packages(include=["billsage", "billsage.*"]),
    python_requires=">=3.10",
)
