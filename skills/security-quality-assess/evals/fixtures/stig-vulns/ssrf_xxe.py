"""Synthetic STIG fixture: SSRF and XXE.

THIS FILE CONTAINS INTENTIONALLY VULNERABLE CODE FOR TESTING PURPOSES.
Placeholder values only; no real endpoints or credentials.

Expected findings:
  - ssrf (unvalidated URL fetched from user input)
  - xxe (XML parsed with external entity resolution enabled)
  - xxe (lxml parser with resolve_entities/no_network disabled)
  - open-redirect-fetch (server follows user-controlled redirects)
"""

import urllib.request
import xml.etree.ElementTree as ET
from lxml import etree


# VULN: SSRF — fetches an arbitrary URL supplied by the caller with no
# allowlist, scheme check, or IP/metadata-endpoint filtering.
def fetch_remote_resource(user_url: str) -> bytes:
    with urllib.request.urlopen(user_url) as resp:  # nosec-looking but unsafe
        return resp.read()


# VULN: server-side webhook preview that follows redirects into internal net
def preview_webhook(target: str) -> str:
    req = urllib.request.Request(target, headers={"User-Agent": "svc-preview"})
    with urllib.request.urlopen(req) as resp:
        return resp.read(2048).decode("utf-8", "ignore")


# VULN: XXE — stdlib parser will resolve external entities in some configs;
# parsing untrusted XML directly enables entity expansion / file disclosure.
def parse_user_xml(xml_bytes: bytes):
    root = ET.fromstring(xml_bytes)
    return {child.tag: child.text for child in root}


# VULN: XXE — lxml parser explicitly enabled to resolve entities and hit network
def parse_config(xml_bytes: bytes):
    parser = etree.XMLParser(resolve_entities=True, no_network=False, dtd_validation=True)
    return etree.fromstring(xml_bytes, parser)


if __name__ == "__main__":
    # e.g. attacker passes http://169.254.169.254/latest/meta-data/
    print(fetch_remote_resource("https://example.invalid/data"))
