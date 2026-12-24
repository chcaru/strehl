"""Step P1's calls under one name, until `bench` itself hands them out: `from bench.picture import *`."""
from .develop import develop
from .field import field
from .look import look
from .offer import asks, offer
from .photograph import stack, stacks
from .renders import renders

__all__ = ['stack', 'stacks', 'look', 'renders', 'field', 'develop', 'offer', 'asks']

try:
    from .help import call                          # lane M0's: a page for each call
except ImportError:
    pass
else:
    for _name in __all__:
        globals()[_name] = call(globals()[_name])
