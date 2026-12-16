from django.shortcuts import render
from django.views.generic import TemplateView


class AboutView(TemplateView):
    """Render the project information page."""

    template_name = 'pages/about.html'


class RulesView(TemplateView):
    """Render the rules page."""

    template_name = 'pages/rules.html'


def csrf_failure(request, reason=''):
    """Render the custom CSRF error without exposing internals."""
    return render(request, 'pages/403csrf.html', status=403)


def page_not_found(request, exception):
    """Render the custom not-found page."""
    return render(request, 'pages/404.html', status=404)


def server_error(request):
    """Render the custom server error."""
    return render(request, 'pages/500.html', status=500)
