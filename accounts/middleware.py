from django.shortcuts import redirect


class RequirePasswordChange:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if (
            request.user.is_authenticated
            and request.user.must_change_password
            and request.resolver_match.url_name not in {"change_password", "logout"}
        ):
            return redirect("change_password")

