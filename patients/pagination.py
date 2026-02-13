from rest_framework.pagination import PageNumberPagination


class OptionalPageSizePagination(PageNumberPagination):
    """Page number pagination that accepts page_size from the client."""
    page_size_query_param = 'page_size'
    max_page_size = 100
