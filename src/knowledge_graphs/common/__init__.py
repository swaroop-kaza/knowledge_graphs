"""Small shared primitives used by more than one capability.

A helper lands here only when two or more modules need the same computation;
each lives here once and callers import it instead of keeping a private copy.
"""
