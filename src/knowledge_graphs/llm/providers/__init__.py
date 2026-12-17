"""Built-in provider implementations. Importing this package registers them all.

Heavy optional packages (``mlx_lm``, ``transformers``, ``llama_cpp``, ``boto3``)
are imported only when a call is made, so registration is cheap.
"""

from . import bedrock, http_apis, local
from .base import HTTPProvider, ProviderImplementation, Transport

__all__ = ["HTTPProvider", "ProviderImplementation", "Transport", "bedrock", "http_apis", "local"]
