// CloudFront Function (viewer request) for the default, S3-backed behavior.
// The landing page is at / and the app under /app/: app routes such as
// /app/history or /app/debate/<id> are served /app/index.html, and old app URLs
// (/login, /practice, ...) redirect under /app. Requests for real files (anything
// with an extension) pass through. /api/* and /ws/* never reach this function.
function handler(event) {
  var request = event.request;
  var uri = request.uri;
  if (/^\/(login|register|practice|debate|history|sessions)(\/|$)/.test(uri)) {
    return { statusCode: 302, statusDescription: "Found", headers: { location: { value: "/app" + uri } } };
  }
  if (uri === "/app") {
    return { statusCode: 301, statusDescription: "Moved Permanently", headers: { location: { value: "/app/" } } };
  }
  var last = uri.substring(uri.lastIndexOf("/") + 1);
  if (last.indexOf(".") === -1) {
    request.uri = uri.indexOf("/app/") === 0 ? "/app/index.html" : "/index.html";
  }
  return request;
}
