import aiohttp
import json

class Imgbb:
    def __init__(self, api_key):
        self.api_key = api_key

    async def upload(self, imgurl):
        url = "https://api.imgbb.com/1/upload"
        payload = {
            "key": self.api_key,
            "image": imgurl,
            "expiration": 15552000
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=payload) as response:
                res = await response.json()
                return res

