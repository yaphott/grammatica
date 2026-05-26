.. _api.builder.json_:

=================
JSON compositions
=================

This page gives an overview of all public grammatica JSON component objects,
functions and methods. All classes and functions exposed in the ``grammatica.builder.json_.*``
and ``grammatica.builder.json_.group.*`` namespaces are public.

The following subpackages are public.

- ``grammatica.builder.json_.null``: Classes and utilities for compositions that construct a grammar to match a JSON null primitive.
- ``grammatica.builder.json_.boolean``: Classes and utilities for compositions that construct a grammar to match a JSON boolean primitive.
- ``grammatica.builder.json_.integer``: Classes and utilities for compositions that construct a grammar to match a JSON integer primitive.
- ``grammatica.builder.json_.float_``: Classes and utilities for compositions that construct a grammar to match a JSON float primitive.
- ``grammatica.builder.json_.group``: Grouped composition classes and utilities to construct a grammar to match a JSON value.
- ``grammatica.builder.json_.group.string``: Classes and utilities for compositions that construct a grammar to match a JSON string primitive.
- ``grammatica.builder.json_.group.object_.``: Classes and utilities for grouped compositions that construct a grammar to match a JSON object.
- ``grammatica.builder.json_.group.array_``: Classes and utilities for grouped compositions that construct a grammar to match a JSON array.

.. warning::

   The ``grammatica.builder.json_.base`` and ``grammatica.builder.json_.group.base``
   top-level modules are PRIVATE. Stable functionality in such modules is not guaranteed.

.. toctree::
   :maxdepth: 3

   null
   boolean
   boolean_literal
   string
   string_literal
   integer
   integer_literal
   float__literal
   array_
   array__literal
   object_
