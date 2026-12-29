#!/usr/bin/env python
import os

from setuptools import setup, find_packages

here = os.path.abspath(os.path.dirname(__file__))
with open(os.path.join(here, 'README.md')) as f:
    README = f.read()
with open(os.path.join(here, 'CHANGES.txt')) as f:
    CHANGES = f.read()

requires = [
    'pymongo>=4.9,<5',
    'lxml>=6.2.1',
    'requests>=2.34.2',
    'certifi>=2026.11.20',
    'urllib3>=2.8.1,<3',
    'idna>=3.22',
    'dnspython>=2.9.2',
    'WebOb>=1.8.11',
    'picles.plumber>=0.10',
    'pyramid>=2.2a1,<3',
    'thriftpy2==0.5.0',
    'thriftpywrap==1.0.0',
    'xylose>=1.35.13',
    'crossrefapi>=1.3',
    'langdetect',
    ]

test_requires = [
    'mocker',
    'nose>=1.0',
    'coverage',
    'mongomock',
    'xmlschema',
]

setup(
    name="articlemeta",
    version='1.48.7',
    description="A SciELO API to load SciELO Articles metadata",
    author="SciELO",
    author_email="scielo-dev@googlegroups.com",
    license="BSD 2-clause",
    url="http://docs.scielo.org",
    keywords='scielo articlemeta',
    packages=find_packages(),
    classifiers=[
        "Development Status :: 1 - Planning",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: BSD License",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.12",
        "Operating System :: POSIX :: Linux",
        "Topic :: System",
        "Topic :: Utilities",
    ],
    python_requires=">=3.11",
    dependency_links=[
        "git+https://github.com/scieloorg/thriftpy2-wrap@01.0.0#egg=thriftpywrap",
        "git+https://github.com/scieloorg/xylose.git@1.35.15#egg=xylose",
    ],
    include_package_data=True,
    zip_safe=False,
    tests_require=test_requires,
    install_requires=requires,
    test_suite="nose.collector",
    entry_points="""\
    [paste.app_factory]
    main = articlemeta:main
    [console_scripts]
    articlemeta_loadmixedcitations=processing.load_mixedcitations:main
    articlemeta_loadbody=processing.load_body:main
    articlemeta_loadlanguages=processing.load_languages:main
    articlemeta_loadsections=processing.load_sections:main
    articlemeta_loadlicense=processing.load_licenses:main
    articlemeta_loaddoi=processing.load_doi:main
    articlemeta_importaffiliation=processing.importaffiliation:main
    articlemeta_fixpages=processing.fixpages:main
    articlemeta_dumparticles=processing.dumparticles:main
    articlemeta_thriftserver=articlemeta.thrift.server:main
    """,
)
