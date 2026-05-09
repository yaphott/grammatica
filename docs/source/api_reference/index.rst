.. _api:

=============
API Reference
=============

This page gives an overview of all public grammatica objects, functions and
methods. All classes and functions exposed in ``grammatica.*`` namespace are public.

The following subpackages are public.

- ``grammatica.grammar``: Classes and utilities for creating and manipulating grammars.
- ``grammatica.builder``: Classes and utilities for building grammars.
- ``grammatica.utils``: Utility functions used throughout the library.

..
    - ``grammatica.errors``: Custom exception and warnings classes that are raised by grammatica.

.. warning::

   The ``grammatica.base`` top-level module is PRIVATE. Stable functionality in
   such modules is not guaranteed.

.. toctree::
   :maxdepth: 2

   grammar/index

.. toctree::
   :maxdepth: 3

   builder/index
