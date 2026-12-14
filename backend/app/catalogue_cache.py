"""Optional generation-based caching for public catalogue pages only."""
import hashlib
import json
import logging
from uuid import uuid4

from redis import Redis
from redis.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from pydantic import ValidationError

from app.config import settings, APP_ENV
from app.schemas.product import ProductListResponse

log = logging.getLogger("smartcommerce")
PREFIX = f"smartcommerce:{APP_ENV}:products:v1:"
VERSION = PREFIX + "generation"
client = None
# Never let the test suite connect to a configured development cache.
if settings.REDIS_URL and APP_ENV != "test":
    try:
        client = Redis.from_url(settings.REDIS_URL.get_secret_value(),
                                socket_timeout=0.25, socket_connect_timeout=0.25,
                                retry=Retry(NoBackoff(), 0), decode_responses=True,
                                max_connections=5)
    except (ValueError, RedisError):
        log.warning('{"event":"cache_config_invalid"}')


def invalidate():
    if client is not None:
        try:
            client.set(VERSION, uuid4().hex)
        except RedisError:
            log.warning('{"event":"cache_invalidation_failed"}')


def page(params, fetch):
    if client is None:
        return fetch()
    try:
        generation = client.get(VERSION)
        if generation is None:
            client.set(VERSION, uuid4().hex, nx=True)
            generation = client.get(VERSION)
        digest = hashlib.sha256(json.dumps(params).encode()).hexdigest()
        key = PREFIX + str(generation) + ":" + digest
        cached = client.get(key)
        if cached is not None:
            return ProductListResponse.model_validate_json(cached)
    except (RedisError, ValidationError, UnicodeError):
        return fetch()
    result = fetch()
    try:
        # Concurrent writers rotate the generation. A late reader can only
        # populate its previous generation, which expires automatically.
        client.set(key, ProductListResponse.model_validate(result).model_dump_json(), ex=30)
    except RedisError:
        log.warning('{"event":"cache_write_failed"}')
    return result
