from rest_framework import response as rest_response, status as rest_statuses


class RequestMessageMixins:
    RETRIEVE_200_MESSAGE = "DATA RETRIEVED SUCCESSFULLY"
    LIST_200_MESSAGE = "LIST RETRIEVED SUCCESSFULLY"
    CREATE_201_MESSAGE = "DATA CREATED SUCCESSFULLY"
    CREATE_200_MESSAGE = "DATA SUCCESS"
    DELETE_204_MESSAGE = "NO CONTENT"
    PATCH_200_MESSAGE = "OBJECT PARTIALLY UPDATED"
    PUT_200_MESSAGE = "OBJECT UPDATED"

    def __init__(self, *args, **kwargs):
        super(RequestMessageMixins, self).__init__(*args, **kwargs)

        def retrieve(request, *args, **kwargs):
            response = super(RequestMessageMixins, self).retrieve(request, *args, **kwargs)
            if response.status_code == rest_statuses.HTTP_200_OK:
                return rest_response.Response(
                    data={
                        "message": getattr(self, f"get_retrieve_message_{response.status_code}")(),
                        "data": response.data,
                        "error": None,
                    },
                    status=response.status_code,
                )

            return response

        def list(request, *args, **kwargs):
            response = super(RequestMessageMixins, self).list(request, *args, **kwargs)
            if response.status_code == rest_statuses.HTTP_200_OK:
                return rest_response.Response(
                    data={
                        "message": getattr(self, f"get_list_message_{response.status_code}")(),
                        "data": response.data,
                        "error": None,
                    },
                    status=response.status_code,
                )

            return response

        def create(request, *args, **kwargs):
            response = super(RequestMessageMixins, self).create(request, *args, **kwargs)
            if response.status_code == rest_statuses.HTTP_201_CREATED:
                return rest_response.Response(
                    data={
                        "message": getattr(self, f"get_create_message_{response.status_code}")(),
                        "data": response.data,
                        "error": None,
                    },
                    status=response.status_code,
                )
            return response

        def destroy(request, *args, **kwargs):
            response = super(RequestMessageMixins, self).destroy(request, *args, **kwargs)
            if response.status_code == rest_statuses.HTTP_204_NO_CONTENT:
                return rest_response.Response(
                    data={
                        "message": getattr(self, f"get_destroy_message_{response.status_code}")(),
                        "data": response.data,
                        "error": None,
                    },
                    status=response.status_code,
                )
            return response

        def patch(request, *args, **kwargs):
            response = super(RequestMessageMixins, self).patch(request, *args, **kwargs)
            if response.status_code == rest_statuses.HTTP_200_OK:
                return rest_response.Response(
                    data={
                        "message": getattr(self, f"get_patch_message_{response.status_code}")(),
                        "data": response.data,
                        "error": None,
                    },
                    status=response.status_code,
                )
            return response

        def put(request, *args, **kwargs):
            response = super(RequestMessageMixins, self).patch(request, *args, **kwargs)
            if response.status_code == rest_statuses.HTTP_200_OK:
                return rest_response.Response(
                    data={
                        "message": getattr(self, f"get_put_message_{response.status_code}")(),
                        "data": response.data,
                        "error": None,
                    },
                    status=response.status_code,
                )
            return response

        if hasattr(self, "put"):
            setattr(self, "put", put)
        if hasattr(self, "patch"):
            setattr(self, "patch", patch)
        if hasattr(self, "list"):
            setattr(self, "list", list)
        if hasattr(self, "create"):
            setattr(self, "create", create)
        if hasattr(self, "retrieve"):
            setattr(self, "retrieve", retrieve)
        if hasattr(self, "destroy"):
            setattr(self, "destroy", destroy)

    def get_retrieve_message_200(self):
        return self.RETRIEVE_200_MESSAGE

    def get_list_message_200(self):
        return self.LIST_200_MESSAGE

    def get_patch_message_200(self):
        return self.PATCH_200_MESSAGE

    def get_put_message_200(self):
        return self.PUT_200_MESSAGE

    def get_create_message_201(self):
        return self.CREATE_201_MESSAGE

    def get_destroy_message_204(self):
        return self.DELETE_204_MESSAGE
