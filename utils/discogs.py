
import json
import aiohttp
import secrets
import time
import hmac
import hashlib
import time
import secrets
from urllib.parse import quote, urlencode, urlparse, parse_qsl
#import config

def oauth_encode(value):
    return quote(str(value), safe="~-._")


def create_signature( # idk might be useful later. Or not. Who cares
    method,
    url,
    params,
    consumer_secret,
    token_secret=""
):
    parsed = urlparse(url)

    base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

    # Sort and encode parameters
    encoded_params = sorted(
        (oauth_encode(k), oauth_encode(v))
        for k, v in params.items()
    )

    parameter_string = "&".join(
        f"{k}={v}" for k, v in encoded_params
    )

    base_string = "&".join([
        method.upper(),
        oauth_encode(base_url),
        oauth_encode(parameter_string)
    ])

    signing_key = (
        f"{oauth_encode(consumer_secret)}&"
        f"{oauth_encode(token_secret)}"
    )

    return oauth_encode(
        hmac.new(
            signing_key.encode(),
            base_string.encode(),
            hashlib.sha1
        ).digest()
    )


def oauth_parameters(consumer_key, token=None):
    params = {
        "oauth_consumer_key": consumer_key,
        "oauth_nonce": secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_version": "1.0"
    }

    if token:
        params["oauth_token"] = token

    return params
import aiohttp


class DiscogsOauth1:
    """
    Hand-Rolling OAuth1.0a for Discogs because the official libraries are sync-only
    """
    API = "https://api.discogs.com"

    def __init__(self, key, secret):
        self.key = key
        self.secret = secret
        self.token = None
        self.token_secret = None
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, *args):
        await self.session.close()

    async def oauth_request(self, url, token=None,
                            token_secret="", extra=None):

        params = {
            "oauth_consumer_key": self.key,
            "oauth_nonce": secrets.token_hex(16),
            "oauth_signature_method": "PLAINTEXT",
            "oauth_timestamp": str(int(time.time())),
            "oauth_version": "1.0",
        }

        if token:
            params["oauth_token"] = token

        if extra:
            params.update(extra)

        # PLAINTEXT signature:
        # consumer_secret & token_secret
        params["oauth_signature"] = (
            oauth_encode(self.secret)
            + "&"
            + oauth_encode(token_secret)
        )

        header = "OAuth " + ", ".join(
            f'{oauth_encode(k)}="{oauth_encode(v)}"'
            for k, v in sorted(params.items())
        )

        async with self.session.post(
            url,
            headers={
                "Authorization": header,
                "User-Agent": "RetroBot/1.0",
            }
        ) as response:
            body = await response.text()

            if response.status != 200:
                raise Exception(
                    f"Discogs OAuth error {response.status}: {body}"
                )

            return dict(parse_qsl(body))


    async def request(
        self,
        url,
        method="GET",
    ):
        oauth = {
            "oauth_consumer_key": self.key,
            "oauth_nonce": secrets.token_hex(16),
            "oauth_signature_method": "PLAINTEXT",
            "oauth_timestamp": str(int(time.time())),
            "oauth_version": "1.0",
            "oauth_token": self.token,
        }

        if not url.startswith(self.API): url = self.API + url

        oauth["oauth_signature"] = (
            quote(self.secret, safe="~-._")
            + "&"
            + quote(self.token_secret, safe="~-._")
        )

        header = "OAuth " + ", ".join(
            f'{quote(k, safe="~-._")}="{quote(str(v), safe="~-._")}"'
            for k, v in sorted(oauth.items())
        )

        async with self.session.request(
            method,
            url,
            headers={
                "Authorization": header,
                "User-Agent": "RetroBot/1.0",
            }
        ) as response:
            body = await response.text()
            response.raise_for_status()

            return await response.json()


    async def create_oauth_flow(self):
        url = "https://api.discogs.com/oauth/request_token"

        oauth = {
            "oauth_consumer_key": self.key,
            "oauth_nonce": secrets.token_hex(16),
            "oauth_signature_method": "PLAINTEXT",
            "oauth_timestamp": str(int(time.time())),
            "oauth_callback": f"http://localhost:5000/discogs/callback", # Temporary, will be adjustable via config.py and dashboard
        }

        # Discogs-specific PLAINTEXT signature
        oauth["oauth_signature"] = quote(self.secret, safe="") + "&"

        header = "OAuth " + ", ".join(
            f'{k}="{quote(str(v), safe="~-._")}"'
            for k, v in oauth.items()
        )

        async with self.session.get(
            url,
            headers={
                "Authorization": header,
                "User-Agent": "RetroBot/1.0",
                "Content-Type": "application/x-www-form-urlencoded",
            }
        ) as response:

            body = await response.text()

            if response.status != 200:
                raise Exception(
                    f"Discogs OAuth error {response.status}: {body}"
                )

            result = dict(parse_qsl(body))

            self.token = result["oauth_token"]
            self.token_secret = result["oauth_token_secret"]

            return (
                "https://www.discogs.com/oauth/authorize"
                f"?oauth_token={self.token}"
            )

    async def finish_oauth_flow(self, verifier):
        result = await self.oauth_request(
            f"{self.API}/oauth/access_token",
            token=self.token,
            token_secret=self.token_secret,
            extra={
                "oauth_verifier": verifier
            }
        )

        self.token = result["oauth_token"]
        self.token_secret = result["oauth_token_secret"]

        return result

class Discogs: # top 10 deprecated class oat
    def __init__(self):
        with open("discogs_access.json") as fd:
            config = json.load(fd)

        self.KEY = config["CONSUMER_KEY"]
        self.CLIENT_SECRET = config["CONSUMER_SECRET"]


    async def get_url(self):
        async with DiscogsOauth1(self.KEY, self.CLIENT_SECRET) as discogs:

            return await discogs.create_oauth_flow()
    