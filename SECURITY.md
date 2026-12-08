# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Report it privately through GitHub instead: open the repository's **Security** tab and choose **Report a vulnerability**. You'll get a reply within a week. If the report is confirmed, a fix is released and you're credited, unless you'd rather not be.

## What anyface protects against

anyface is built for running your own functions on your own machine. By default:

- **Servers listen on `127.0.0.1` only**, so other machines can't reach them.
- **Requests must be addressed to localhost.** A request with any other `Host` header is rejected, which blocks DNS-rebinding attacks from malicious websites.
- **The web form only accepts submissions from its own page.** A cross-site `POST` from another website is refused with `403`.
- **The REST API only accepts JSON bodies**, so plain HTML forms on other sites can't call it.
- **Uploads are kept in a private temporary folder.** Filenames are reduced to their last part, so an upload can't be written outside that folder. The folder is deleted when the server stops.
- **Upload size is limited** to 200 MB per request.
- **Returned files are always sent as downloads**, never rendered as pages, and every response carries `nosniff`, `X-Frame-Options: DENY` and a strict Content Security Policy.
- **All text is HTML-escaped** before it's shown in the page.
- **Download links use random, unguessable tokens**, and only files your function returned can be downloaded.

## What you are responsible for

- **Login is opt-in.** If you start a server with `--host 0.0.0.0` (or any non-local address) without `--token-env`, anyone who can reach that address can run your functions, and anyface prints a warning. With `--token-env`, the web form asks for the token and the REST API wants `Authorization: Bearer <token>`.
- **anyface serves plain HTTP.** On an untrusted network, put a TLS proxy in front, or the token and your data can be read in transit.
- **Keep the token secret and long.** It is read only from an environment variable, must be at least 16 characters, and is compared in constant time. Anyone who has it can run your functions.
- **`Path` parameters are real file paths.** Through the REST API and MCP, the caller chooses the path, and your function can read whatever that path points to. Validate paths inside your function if that matters.
- **MCP gives an AI assistant your function.** Whatever the function can do, the assistant can ask it to do. Expose only functions you're comfortable with.
- **Error messages are shown to local callers.** On a non-local REST bind, the API returns a generic message instead and logs the details to your terminal. The web form always shows the error message.

## Supported versions

Security fixes go into the latest release.
