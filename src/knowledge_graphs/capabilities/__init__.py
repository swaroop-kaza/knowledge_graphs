"""One sub-package per taxonomy capability (``capabilities/<capability_id>/``).

Each package holds ``port.py`` (the capability's single Protocol) and one
module per variant, registered with ``@variant(capability, technique)``.
"""
