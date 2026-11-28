from setuptools import find_packages, setup

VERSION = "[VERSION]"
NAME = "bleak"

setup(
    name=NAME,
    version=VERSION,
    packages=find_packages(exclude=("tests", "examples", "docs")),
)
