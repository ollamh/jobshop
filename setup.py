import setuptools
from distutils.core import setup

setup(
    name='coralengine',
    author='Andrey Sinitsyn, Fabio Missio',
    author_email='andrey.sinitsyn@cogitoweb.it, fabio.missio@cogitoweb.it',
    version='0.2.0',
    url='https://cogitoweb.it',
    packages=setuptools.find_packages(),
    install_requires=[
        'ortools==7.4.7247',
        'sortedcontainers==2.1.0',
        'numpy==1.18.2',
        'matplotlib==3.2.1'
    ],
    py_modules=['coralengine']
)
