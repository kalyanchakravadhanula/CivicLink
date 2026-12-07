from django.conf import settings
from django.http import HttpResponse
from django.views.static import serve


def spa(request, path=''):
    """Serve the built React files; unknown paths get index.html so that
    browser refresh works on any screen."""
    dist = settings.FRONTEND_DIST
    index = dist / 'index.html'
    if not index.exists():
        return HttpResponse('Frontend not built yet. Run: cd frontend && npm install && npm run build',
                            content_type='text/plain', status=503)
    target = (dist / path).resolve()
    if path and target.is_file() and dist.resolve() in target.parents:
        return serve(request, path, document_root=dist)
    return serve(request, 'index.html', document_root=dist)
