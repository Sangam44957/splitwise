"""
Standardized API response helpers and custom exception handler.
Reference: AI_CONTEXT.md Section 11.4 (Response Format)

All responses follow:
  Success: {"success": true,  "data": {...}, "message": "...", "errors": null}
  Error:   {"success": false, "data": null,  "message": "...", "errors": {...}}
"""
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler
from django_ratelimit.exceptions import Ratelimited


def success_response(data=None, message=None, status_code=200):
    """Return a standardized success response."""
    return Response(
        {
            'success': True,
            'data': data,
            'message': message,
            'errors': None,
        },
        status=status_code,
    )


def error_response(errors=None, message=None, status_code=400):
    """Return a standardized error response."""
    return Response(
        {
            'success': False,
            'data': None,
            'message': message,
            'errors': errors,
        },
        status=status_code,
    )


def custom_exception_handler(exc, context):
    """
    Wrap DRF's default exception handling in the standard envelope.
    Keeps field-level validation errors intact under 'errors'.
    """
    if isinstance(exc, Ratelimited):
        return error_response(
            message='Too many requests. Please try again later.',
            status_code=429
        )

    response = drf_exception_handler(exc, context)

    if response is not None:
        # Determine a human-readable message
        if isinstance(response.data, dict):
            message = response.data.pop('detail', None)
            errors = response.data if response.data else None
        elif isinstance(response.data, list):
            message = response.data[0] if response.data else None
            errors = {'non_field_errors': response.data}
        else:
            message = str(response.data)
            errors = None

        response.data = {
            'success': False,
            'data': None,
            'message': str(message) if message else 'An error occurred.',
            'errors': errors,
        }

    return response
