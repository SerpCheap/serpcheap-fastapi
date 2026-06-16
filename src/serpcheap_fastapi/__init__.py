from .client import AsyncSerpCheap
from .deps import SerpCheapDep, get_client, init_app
from .errors import install_exception_handler
from .version import VERSION

__version__ = VERSION

__all__ = [
    "AsyncSerpCheap",
    "SerpCheapDep",
    "get_client",
    "init_app",
    "install_exception_handler",
    "VERSION",
    "__version__",
]
