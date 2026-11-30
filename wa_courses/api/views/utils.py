from functools import wraps

from asgiref.sync import iscoroutinefunction

from django.utils.cache import patch_vary_headers
from django.middleware.cache import CacheMiddleware
from django.http import HttpRequest

from django.utils.decorators import decorator_from_middleware_with_args

from rest_framework.request import Request


def cache_page(timeout, *, cache=None, key_prefix=None, condition=lambda req: True):
    """
    Decorator for views that tries getting the page from the cache and
    populates the cache if the page isn't in the cache yet.

    The cache is keyed by the URL and some data from the headers.
    Additionally there is the key prefix that is used to distinguish different
    cache areas in a multi-site setup. You could use the
    get_current_site().domain, for example, as that is unique across a Django
    project.

    Additionally, all headers from the response's Vary header will be taken
    into account on caching -- just like the middleware does.
    """
    cache_func = decorator_from_middleware_with_args(CacheMiddleware)(
        page_timeout=timeout,
        cache_alias=cache,
        key_prefix=key_prefix,
    )

    def decorator(func):
        @wraps(func)
        def inner_wrap(*args, **kwargs):
            request = kwargs.get("request")
            # since I don't know how the request might be passed
            # decided to compare across it arguments
            check = False
            if not request:
                check = all(
                    (
                        condition(req)
                        for req in args
                        if isinstance(req, (Request, HttpRequest))
                    )
                )
            actual_check = check or (request and condition(request))
            if actual_check:
                result = cache_func(func)(*args, **kwargs)

                return result

            return func(*args, **kwargs)

        return inner_wrap

    return decorator


def vary_on_headers(*headers, condition=lambda req: True):
    """
    A view decorator that adds the specified headers to the Vary header of the
    response. Usage:

       @vary_on_headers('Cookie', 'Accept-language')
       def index(request):
           ...

    Note that the header names are not case-sensitive.
    """

    def decorator(func):
        if iscoroutinefunction(func):

            async def _view_wrapper(request, *args, **kwargs):
                response = await func(request, *args, **kwargs)
                check = condition(request)
                if check:
                    patch_vary_headers(response, headers)
                return response

        else:

            def _view_wrapper(request, *args, **kwargs):
                response = func(request, *args, **kwargs)
                check = condition(request)
                if check:
                    patch_vary_headers(response, headers)
                return response

        return wraps(func)(_view_wrapper)

    return decorator
