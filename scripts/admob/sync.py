"""Read existing AdMob IDs; never create resources implicitly."""
import argparse
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode

def request(url, data=None, token=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    with urlopen(Request(url, data=data, headers=headers), timeout=30) as response:
        return json.load(response)

def access_token():
    data = urlencode({"client_id": os.environ["ADMOB_CLIENT_ID"],
                      "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
                      "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"],
                      "grant_type": "refresh_token"}).encode()
    return request("https://oauth2.googleapis.com/token", data)["access_token"]

def list_all(account, resource, field, token):
    url = f"https://admob.googleapis.com/v1/accounts/{account}/{resource}"
    items, page = [], None
    while True:
        query = {"pageSize": 100}
        if page:
            query["pageToken"] = page
        result = request(url + "?" + urlencode(query), token=token)
        items.extend(result.get(field, []))
        page = result.get("nextPageToken")
        if not page:
            return items

def unique(items, description):
    if len(items) != 1:
        raise ValueError(f"{description}: expected exactly one match, found {len(items)}. Check AdMob console.")
    return items[0]

def resolve(spec, apps, units):
    output = {}
    for platform, config in spec.items():
        if platform not in ("android", "ios"):
            raise ValueError("Unsupported platform")
        app = unique([a for a in apps if a.get("platform") == platform.upper()
                      and (a.get("appId") == config["app_id"] if "app_id" in config
                           else a.get("linkedAppInfo", {}).get("appStoreId") == config["store_id"])],
                     platform + " app")
        app_id = app["appId"]
        if not re.fullmatch(r"ca-app-pub-\d+~\d+", app_id):
            raise ValueError("Invalid app ID")
        result = {"app_id": app_id, "units": {}}
        for slot, wanted in config["units"].items():
            unit = unique([u for u in units if u.get("appId") == app_id
                           and u.get("displayName") == wanted["name"]
                           and u.get("adFormat") == wanted["format"]], platform + "/" + slot)
            uid = unit["adUnitId"]
            if not re.fullmatch(r"ca-app-pub-\d+/\d+", uid) or uid in result["units"].values():
                raise ValueError("Invalid or duplicate ad unit ID")
            result["units"][slot] = uid
        output[platform] = result
    return output

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    account = os.environ["ADMOB_PUBLISHER_ID"]
    if not re.fullmatch(r"pub-\d+", account):
        raise ValueError("Invalid publisher ID")
    token = access_token()
    spec = json.loads(Path(args.spec).read_text())
    output = resolve(spec, list_all(account, "apps", "apps", token),
                     list_all(account, "adUnits", "adUnits", token))
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, indent=2) + "\n")

if __name__ == "__main__":
    main()
