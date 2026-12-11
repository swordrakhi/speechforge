// CloudFront Function (viewer request) for the default, S3-backed behavior:
// client-side routes such as /history or /debate/<id> are served index.html.
// Requests for real files (anything with an extension) pass through unchanged.
// /api/* and /ws/* never reach this function: they use their own behaviors.
function handler(event) {
  var request = event.request;
  var uri = request.uri;
  var last = uri.substring(uri.lastIndexOf("/") + 1);
  if (last.indexOf(".") === -1) {
    request.uri = "/index.html";
  }
  return request;
}
