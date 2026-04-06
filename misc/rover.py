import aiohttp
import asyncio

class Rover:
    def __init__(self, token, guildId):
        self.token = token
        self.guildId = guildId

    async def discordToRoblox(self, discordId):
        url = f"https://registry.rover.link/api/guilds/{self.guildId}/discord-to-roblox/{discordId}"
        headers = {
            'Authorization': f"Bearer {self.token}"
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        posts = await response.json()
                        return posts
                    else:
                        print('Error:', response.status)
                        print('Response Content:', await response.text())
                        return None
        except Exception as e:
            return e
