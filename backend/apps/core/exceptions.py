from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        body = {"code": response.status_code, "message": _extract_message(response.data), "data": None}
        if isinstance(response.data, dict) and "detail" not in response.data:
            body["errors"] = response.data
        response.data = body
    return response


def _extract_message(data):
    if isinstance(data, dict):
        if "detail" in data:
            return str(data["detail"])
        for v in data.values():
            if isinstance(v, list) and v:
                return str(v[0])
            return str(v)
    if isinstance(data, list) and data:
        return str(data[0])
    return str(data)


def success_response(data=None, message="ok", status_code=status.HTTP_200_OK):
    return Response({"code": 0, "message": message, "data": data}, status=status_code)
