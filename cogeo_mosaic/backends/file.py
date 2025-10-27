"""cogeo-mosaic File backend."""

import json
import pathlib

import attr
from cachetools import TTLCache, cached
from cachetools.keys import hashkey

from cogeo_mosaic.backends.base import BaseBackend
from cogeo_mosaic.backends.utils import _compress_gz_json, _decompress_gz
from cogeo_mosaic.cache import cache_config
from cogeo_mosaic.errors import _FILE_EXCEPTIONS, MosaicError, MosaicExistsError
from cogeo_mosaic.mosaic import MosaicJSON


@attr.s
class FileBackend(BaseBackend):
    """Local File Backend Adapter"""
    _backend_name = 'File'

    def write(self, overwrite: bool=False):
        """Write mosaicjson document to a file."""
        if not self.mosaic:
            raise MosaicError("No mosaic data to write")
        
        path = pathlib.Path(self.input)
        
        if path.exists() and not overwrite:
            raise MosaicExistsError(f"Mosaic file '{path}' already exists")
        
        # Create parent directories if they don't exist
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert mosaic to dict for serialization
        mosaic_dict = self.mosaic.dict()
        
        try:
            if str(path).endswith('.gz'):
                # Write compressed JSON
                data = _compress_gz_json(mosaic_dict)
                with open(path, 'wb') as f:
                    f.write(data)
            else:
                # Write regular JSON
                with open(path, 'w') as f:
                    json.dump(mosaic_dict, f)
        except Exception as e:
            raise MosaicError(f"Failed to write mosaic file: {e}")

    @cached(TTLCache(maxsize=cache_config.maxsize, ttl=cache_config.ttl),
        key=lambda self: hashkey(self.input))
    def _read(self) -> MosaicJSON:
        """Get mosaicjson document."""
        path = pathlib.Path(self.input)
        
        try:
            if str(path).endswith('.gz'):
                # Read compressed JSON
                with open(path, 'rb') as f:
                    data = f.read()
                mosaic_dict = _decompress_gz(data)
            else:
                # Read regular JSON
                with open(path, 'r') as f:
                    mosaic_dict = json.load(f)
            
            return MosaicJSON(**mosaic_dict)
            
        except _FILE_EXCEPTIONS as e:
            raise MosaicError(f"Failed to read mosaic file '{path}': {e}")
        except json.JSONDecodeError as e:
            raise MosaicError(f"Invalid JSON in mosaic file '{path}': {e}")
