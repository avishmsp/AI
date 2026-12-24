# Gemini Chat

A small local web chat app powered by the Google Gemini API. The API key is
read by the Python server and is never sent to the browser.

## Create an API key

1. Open [Google AI Studio](https://aistudio.google.com/apikey).
2. Create a Gemini API key (or use a newly rotated key).
3. Keep the key private. Do not paste it into source files or share it.

The key shared in chat should be revoked before use. Anyone with a leaked key
may be able to use the associated project and incur charges.

## Run locally

Requires Python 3.9 or newer. No third-party Python packages are required.

```sh
cd AI
export GEMINI_API_KEY="your-key-here"
python3 server.py
```

Then open <http://localhost:8000>. To use a different Gemini model, set
`GEMINI_MODEL` in your environment. The default is `gemini-2.5-flash`.
On macOS, the server uses `/etc/ssl/cert.pem` if Python has no default CA
bundle configured. Set `SSL_CERT_FILE` to a trusted CA bundle path to override
that choice.

## Security notes

- The key is only read by `server.py` from the process environment and is sent
  to Google over HTTPS in the API request header.
- Do not commit API keys. `.env` is ignored by Git; `.env.example` is safe to
  share and contains no credentials.
- The local server binds to `127.0.0.1` and is intended for development, not
  production deployment.
