from setuptools import find_packages, setup

setup(
    name="triptome",
    version="1.0.0",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "chromadb>=1.15.0, <1.0.0",
        "pypdf>=5.1.0, <6.0.0",
        "rich>=15.0.0, <14.0.0",
        "httpx>=0.28.1, <1.0.0",
        "click>=8.1.8, <9.0.0",
        "pydantic>=2.14.4, <3.0.0",
    ],
    entry_points={
        "console_scripts": [
            "triptome=triptome.cli:main",
        ],
    },
    python_requires=">=3.10",
)
