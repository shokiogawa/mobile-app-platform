import unittest
from sync import resolve

class ResolveTest(unittest.TestCase):
    def test_resolution_and_missing(self):
        spec = {"android": {"store_id": "example.app", "units": {
            "stats": {"name": "stats", "format": "BANNER"}}}}
        apps = [{"platform": "ANDROID", "appId": "ca-app-pub-123~456",
                 "linkedAppInfo": {"appStoreId": "example.app"}}]
        units = [{"appId": apps[0]["appId"], "displayName": "stats",
                  "adFormat": "BANNER", "adUnitId": "ca-app-pub-123/789"}]
        self.assertEqual(resolve(spec, apps, units)["android"]["units"]["stats"], units[0]["adUnitId"])
        with self.assertRaises(ValueError):
            resolve(spec, apps, [])
        with self.assertRaises(ValueError):
            resolve(spec, apps, units * 2)

if __name__ == "__main__":
    unittest.main()
