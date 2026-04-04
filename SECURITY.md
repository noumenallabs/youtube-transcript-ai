# Security Policy

## Supported Versions

We release patches for security vulnerabilities for the following versions:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly:

**Do NOT open a public GitHub issue.**

Instead:

1. Email the maintainers directly (see GitHub profile)
2. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will respond within 48 hours and provide an expected timeline for a fix.

## Security Best Practices

When using this tool:

### API Keys
- Store API keys in `.env` file (NOT in code)
- Never commit `.env` to version control
- Rotate API keys regularly
- Use minimum required API permissions

### Dependencies
- Keep dependencies updated
- Review `requirements.txt` regularly
- Use `pip install --upgrade` cautiously

### Data Privacy
- Downloaded audio is temporarily stored in `tmp/`
- Audio is auto-deleted after transcription
- Transcripts are stored locally in `outputs/`
- For cloud backends (Groq/OpenAI), audio is sent to their servers

### Network Security
- Use HTTPS for all API calls (handled automatically)
- Verify SSL certificates (enabled by default)
- Be cautious with public WiFi when using API keys

## Known Security Considerations

### API Backend Usage
- **MLX**: Fully local, no data leaves your machine
- **Groq**: Audio sent to Groq servers for transcription
- **OpenAI**: Audio sent to OpenAI servers for transcription
- **Local**: Fully local, no data leaves your machine

Review each backend's privacy policy before use.

### YouTube Content
- Respect YouTube's Terms of Service
- Only transcribe content you have rights to
- Some videos may be copyrighted

## Disclosure Policy

When we receive a security bug report, we will:

1. Confirm the vulnerability
2. Determine severity and impact
3. Develop and test a fix
4. Release a security patch
5. Publicly disclose after fix is released

## Security Updates

Security updates will be released as patch versions (e.g., 1.0.1).

Subscribe to GitHub releases to be notified of security updates.
