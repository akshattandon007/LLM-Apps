from setuptools import find_packages, setup

setup(
    name="plotlink",
    version="1.0.0",
    description="Scene-Memory TV Episode Finder — describe a scene, find the episode",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "click>=8.0",
        "sentence-transformers>=2.2.0",
        "chromadb>=0.4.0",
    ],
    entry_points={
        "console_scripts": [
            "plotlink=plotlink.main:cli",
        ],
    },
    python_requires=">=3.9",
)
