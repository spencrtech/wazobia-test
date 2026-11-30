from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes


class StandardResultsSetPagination(PageNumberPagination):
    """Page-number pagination that always returns {count, results}.

    - `page` selects the page, `page_size` overrides the default size.
    - Pairs with HandleDefaultPagination so `paginate=false` can return the full
      filtered set (for exports) when needed.
    """

    page_size = 15
    page_size_query_param = "page_size"
    max_page_size = 1000


class CustomPageNumberPagination(PageNumberPagination):
    page_size = None
    max_page_size = None
    page_count = None
    page_query_description = "Allows Customized Page Size"


class HandleDefaultPagination:
    @extend_schema(
        summary="A view that can be paginated and also be turned into a list",
        parameters=[
            OpenApiParameter(
                name="paginate",
                description="Specify to paginate the list of items returned",
                required=False,
                type=OpenApiTypes.BOOL,
                enum=[True, False],
                examples=[
                    OpenApiExample(**{"value": True, "summary": "Returns a paginated response", "name": "paginate"}),
                    OpenApiExample(**{"value": False, "summary": "Returns a list item", "name": "Don't Paginated"}),
                ],
                default=True,
            )
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        paginate = request.query_params.get("paginate", "true") == "true"
        queryset = self.filter_queryset(self.get_queryset())
        if paginate:
            return super().list(request, *args, **kwargs)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class HandlePagination:
    @extend_schema(
        summary="A view that can be paginated and also be turned into a list",
        parameters=[
            OpenApiParameter(
                name="paginate",
                description="Specify to paginate the list of items returned",
                required=False,
                type=OpenApiTypes.BOOL,
                enum=[True, False],
                examples=[
                    OpenApiExample(**{"value": True, "summary": "Returns a paginated response", "name": "paginate"}),
                    OpenApiExample(**{"value": False, "summary": "Returns a list item", "name": "Don't Paginated"}),
                ],
                default=False,
            )
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        paginate = request.query_params.get("paginate", "false") == "true"
        queryset = self.filter_queryset(self.get_queryset())
        if paginate:
            return super().list(request, *args, **kwargs)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
