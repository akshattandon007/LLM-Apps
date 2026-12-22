"""PortMatch — setup for pip install."""

from setuptools import setup, find_packages

setup(
    name="portmatch",
    version="1.0.0",
    description="Find the right travel plug adapter and voltage converter for any destination",
    author="Hermes AI",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "portmatch": ["data/*.json"],
    },
    install_requires=[],
    entry_points={
        "console_scripts": [
            "portmatch=portmatch.cli:main",
        ],
    },
    python_requires=">=3.10",
)
