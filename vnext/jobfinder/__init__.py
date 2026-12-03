"""Job Finder, vnext: find jobs, prepare applications and apply with Playwright or Selenium.

No server, no MCP, no Streamlit. Data lives in private/ (SQLite + YAML), the dashboard is a
static HTML file, and an AI assistant works with it through the skills in ../skills and this CLI.
"""
__version__ = "2.0.0-vnext"


def _trust_certifi() -> None:
    """Python from python.org on macOS ships with an empty certificate store until its "Install
    Certificates" step is run, and then every HTTPS feed fails. Use certifi's store in that case."""
    import os
    import ssl

    if os.environ.get("SSL_CERT_FILE") or os.path.exists(ssl.get_default_verify_paths().openssl_cafile):
        return
    try:
        import certifi
    except ImportError:
        return
    os.environ["SSL_CERT_FILE"] = certifi.where()


_trust_certifi()
