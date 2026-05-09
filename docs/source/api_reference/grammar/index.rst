.. _api.grammar:

========
Grammars
========

This page gives an overview of all public grammatica grammar objects, functions
and methods. All classes and functions exposed in ``grammatica.grammar.*`` namespace
are public.

The following subpackages are public.

- ``grammatica.grammar.char_range``: Classes and utilities for character range expressions.
- ``grammatica.grammar.derivation_rule``: Classes and utilities for derivation rules.
- ``grammatica.grammar.string``: Classes and utilities for string literal expressions.
- ``grammatica.grammar.group``: Classes and utilities for grouped grammar expressions.
- ``grammatica.grammar.group.and_``: Classes and utilities for logical AND operations.
- ``grammatica.grammar.group.or_``: Classes and utilities for logical OR operations.

.. warning::

   The ``grammatica.grammar.base`` and  ``grammatica.grammar.group.base`` top-level
   modules are PRIVATE. Stable functionality in such modules is not guaranteed.

.. toctree::
   :maxdepth: 3

   char_range
   derivation_rule
   string
   group/and_
   group/or_
