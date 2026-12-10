const SITE_ORIGIN = 'https://philosophy-of-the-left-hand-path.org';
const SITE_ORIGIN_TOKEN = '{{SITE_ORIGIN}}';
const SEO_CONTENT_TYPES = ['text/html', 'application/xml', 'text/xml', 'text/plain'];

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/$/, '');
    const redirects = {
      '/terms': '/philosophy/glossary',
      '/terms.html': '/philosophy/glossary',
      '/philosophy': '/philosophy/foundations',
      '/philosophy.html': '/philosophy/foundations',
    };
    if (redirects[path]) {
      // Browsers retain the incoming fragment when Location has no fragment.
      return Response.redirect(new URL(redirects[path] + url.search, url.origin), 301);
    }
    const response = await env.ASSETS.fetch(request);

    if (response.status !== 200 || request.method !== 'GET') {
      return response;
    }

    const contentType = response.headers.get('content-type') || '';
    if (!SEO_CONTENT_TYPES.some((type) => contentType.includes(type))) {
      return response;
    }

    const body = await response.text();
    const headers = new Headers(response.headers);
    headers.delete('content-encoding');
    headers.delete('content-length');
    headers.delete('etag');

    return new Response(body.replaceAll(SITE_ORIGIN_TOKEN, SITE_ORIGIN), {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
  },
};
