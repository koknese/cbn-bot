# account.py  
## this shall handle all things about opening, removing, and moderating accounts
import discord
import json
import os
import sqlite3
import time
import math
import datetime
import requests
from discord import app_commands, Embed, ui
from misc.rover import Rover
from discord.utils import get, format_dt
from discord.ext import commands
from discord.ext.commands import GroupCog
from discord.app_commands import Group, command
from dotenv import load_dotenv
from ast import literal_eval
from typing import Literal

server_id = int(os.getenv("SERVER_ID"))
rover = Rover(str(os.getenv("ROVER")), server_id)

#
# Management gui
#
def getGreeting(time):
    current_time = time.strftime('%H:%M:%S')  # Current Time in HH:MM:SS Format
    current_hour = int(time.strftime('%H'))  # Extracting the Hour Part
    current_day = time.strftime('%A')  # Extracting the Hour Part
    print(current_day)

    if str(current_day) == "Friday":
        return "Happy Friday"
    elif current_hour < 6:
        return "Good Night"
    elif current_hour < 12:
        return "Good Morning"
    elif current_hour < 16:
        return "Good Afternoon"
    elif current_hour < 20:
        return "Good Evening"
    else:
        return "Hello"

def getHeadshot(userId):
    userRawHeadshot = f"https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={userId}&format=png&size=352x352"
    response = requests.get(userRawHeadshot)
    if response.status_code == 200:
        userParsedHeadshot = response.json()
        userFinalHeadshot = userParsedHeadshot['data'][0]['imageUrl']
        print(f"getHeadshot :: Fetched headshot of {userId}")
        return userFinalHeadshot
    else:
        placeholderImg = "https://external-content.duckduckgo.com/iu/?u=https%3A%2F%2Fi.imgflip.com%2Fd0tb7.jpg&f=1&nofb=1&ipt=e1c23bf6c418254a56c19b09cc9ece6238ead393652e54278f0d535f9fb81c56"
        return placeholderImgclass 

class Balance(ui.LayoutView):
    def __init__(self, *, account:int, roblox_id:int, greeting:str, balance:int, originalInteraction:any, affiliations:str) -> None:
        super().__init__(timeout=None)
        self.thumbnail = ui.Thumbnail(media=getHeadshot(roblox_id))
        self.title = ui.TextDisplay(f"## <:Manage:1490420763264679957> Welcome to T-Bank:tm:, a **CBN** utility.\n{greeting}, **<@{originalInteraction.user.id}>**")
        self.balance= ui.TextDisplay(f"<:Balance:1490435586094403715> `PA{account}` has **{balance}**N$")
        self.affiliations = ui.TextDisplay(f"### Affiliations\n{affiliations}")
        self.tip= ui.TextDisplay(f"-# TIP: All command groups have help commands. Lost? Run /account help")
        self.separator = ui.Separator(visible=True)
        self.section = ui.Section(self.title, accessory=self.thumbnail)

        container = ui.Container(
            self.section,
            self.separator,
            self.balance,
            self.separator,
            self.affiliations,
            self.separator
        )
        self.add_item(container)

class Accounts(GroupCog, group_name="account", group_description="Account management"):
    def __init__(self, bot):
        self.bot = bot

    @command(
        name="open",
        description="Open a new account for a physical person."
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def openAccount(self, interaction:discord.Interaction):
        conn = sqlite3.connect('personalAccounts.db')
        cursor = conn.cursor()
        # Creating a table if there isnt one
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS "accounts" (
	     "userId"	INTEGER NOT NULL UNIQUE,
	     "balance"	INTEGER,
	     "affiliations"	TEXT,
	     "flags"	TEXT
        );""")

        cursor.execute(f"SELECT * FROM accounts WHERE userId={interaction.user.id};")
        output = cursor.fetchall()
        if output != []:
            await interaction.response.send_message("You already have an account!", ephemeral=True)
        else:
            cursor.execute(f"INSERT INTO accounts (userId, balance, affiliations) VALUES (?,?,?)", (interaction.user.id, 0, "[]"))
            conn.commit()
            embed = discord.Embed(
                color=3066993,
                title=f"Personal account `PA{interaction.user.id}` has been opened!",
                description="You may now:\n- request affiliations from organisations using `/account request-affiliation`\n- receive and send Nowhereville Dollars\n- create organizations using `/organization create`",
            )
            embed.set_author(
                name="Account created",
                icon_url="https://github.com/allthingslinux/tux/blob/3bc35fa89cc43e450f6d4402c9df5ece338e53db/assets/emojis/tux_success.png?raw=true",
            )
            embed.set_footer(
                text="Fraudulent actions will add restrictions to your account!",
            )
            await interaction.response.send_message(embed=embed)
            audit = interaction.client.get_channel(1490434752958959657)
            embed.description = None
            await audit.send(embed=embed)

        conn.close()
    
    @command(
        name="view",
        description="View an organization account."
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def viewAccount(self, interaction:discord.Interaction, user:discord.User = None):
        await interaction.response.defer(thinking=True)
        rover_response = await rover.discordToRoblox(discordId=user.id if user else interaction.user.id)

        conn = sqlite3.connect('personalAccounts.db')
        cursor = conn.cursor()
        connOrg = sqlite3.connect('organizations.db')
        cursorOrg = connOrg.cursor()

        cursor.execute(f"SELECT balance FROM accounts WHERE userId={interaction.user.id if user == None else user.id}")
        cursorOrg.execute(f"SELECT * FROM organizations WHERE members LIKE '%{interaction.user.id if user == None else user.id}%'")
        output = cursor.fetchall()
        affiliations = cursorOrg.fetchall()
        orgString = ""
        for org in affiliations:
            orgString += f"- {org[0]} `{org[1]}`\n"
        if output == []:
            await interaction.followup.send("This user does not have a personal account yet!", ephemeral=True)
        else:
            await interaction.followup.send(view=Balance(
                    account=interaction.user.id if user == None else user.id,
                    roblox_id=rover_response["robloxId"],
                    greeting=getGreeting(datetime.datetime.now()),
                    balance=output[0][0],
                    originalInteraction=interaction,
                    affiliations=orgString
                ), allowed_mentions=None)
    
    
    @command(
        name="send",
        description="Send money to an account"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def sendMoneyPa(self, interaction:discord.Interaction, beneficiary:str, amount:int, reason:str):
        class Paybtn(discord.ui.View):
            def __init__(self, *, timeout=180, connection1:any, connection2:any, cursor2:any, beneficiary:str, taxed_Money:int, tax:int, reason:str):
                self.connection1 = connection1
                self.connection2 = connection2
                self.cursor2 = cursor2
                self.beneficiary = beneficiary
                self.taxed_Money = taxed_Money
                self.tax = tax
                self.reason = reason
                super().__init__(timeout=timeout)
            @discord.ui.button(label="Pay",style=discord.ButtonStyle.green)
            async def pay(self,interaction:discord.Interaction, button:discord.ui.Button):
                button.disabled=True
                cursor = self.connection1.cursor()
                __import__('pprint').pprint(self.beneficiary)
                __import__('pprint').pprint(type(self.beneficiary))
                if self.beneficiary.isdigit(): #only PAs are integers
                    if self.beneficiary == interaction.user.id:
                        await interaction.response.send_message("You cannot send money to yourself!")
                        return
                    __import__('pprint').pprint("Determined as pa")
                    self.cursor2.execute(f"UPDATE organizations SET balance = balance + {self.tax} WHERE id = 'NFO0000000000000000';")
                    cursor.executescript(f"""
                        UPDATE accounts SET balance = balance + {self.taxed_Money} WHERE userId = {self.beneficiary}; 
                        UPDATE accounts SET balance = balance - {self.taxed_Money + self.tax} WHERE userId = {interaction.user.id};
                    """)
                else:
                    __import__('pprint').pprint("Determined as fto")
                    cursor.execute(f"UPDATE accounts SET balance = balance - {self.taxed_Money + self.tax} WHERE userId = {interaction.user.id}")
                    self.cursor2.executescript(f"""
                        UPDATE organizations SET balance = balance + {self.taxed_Money} WHERE id = '{self.beneficiary}';
                        UPDATE organizations SET balance = balance + {self.tax} WHERE id = 'NFO0000000000000000';
                    """)

                self.connection2.commit()
                self.connection1.commit()
                self.connection1.close()
                self.connection2.close()

                embed = discord.Embed(
                    color=2806898,
                    title=f"{self.taxed_Money} paid to PA{self.beneficiary}",
                )
                embed.set_author(
                    name="T-Bank audit",
                    icon_url="https://github.com/allthingslinux/tux/blob/3bc35fa89cc43e450f6d4402c9df5ece338e53db/assets/emojis/tux_success.png?raw=true",
                )
                embed.set_footer(
                    text="TIP: Organizations have a lower outgoing tax than PAs",
                )
                embed.add_field(
                    name="Invoice",
                    value=f"```\nReason: \"{self.reason}\"\n\nPA{interaction.user.id} +=({taxed_Money})=> {self.beneficiary}\n---\nPA{interaction.user.id} +=({tax})=> NFO0000000000000000\n```",
                    inline=True,
                )
                await interaction.response.send_message(embed=embed)
                audit = interaction.client.get_channel(1490434752958959657)
                await audit.send(embed=embed)

        conn = sqlite3.connect('personalAccounts.db')
        cursor = conn.cursor()
        cursor.execute(f"SELECT balance FROM accounts WHERE userId={interaction.user.id}")
        senderBal = cursor.fetchone()[0]
        conn2 = sqlite3.connect('organizations.db')
        cursor2 = conn2.cursor()
        if amount <= 0:
            await interaction.response.send_message("You cannot send null values!", ephemeral=True)
            return
        
        await interaction.response.defer(thinking=True, ephemeral=True)
        embed = discord.Embed(
            color=15105570,
            title=f"You are about to pay {amount}N$ PBT",
        )
        embed.set_author(
            name="T-Bank warning",
            icon_url="https://github.com/allthingslinux/tux/blob/3bc35fa89cc43e450f6d4402c9df5ece338e53db/assets/emojis/warn.png?raw=true",
        )
        embed.set_footer(
            text="TIP: Organizations have a lower outgoing tax than PAs",
        )
        tax = int(amount*0.13)
        if beneficiary[:3] in ["FTO", "NFO"]:
            cursor2.execute(f"SELECT name,icon,balance FROM organizations WHERE id=?",(beneficiary,))
            beneficiaryData = cursor2.fetchone()
            if beneficiaryData:
                if senderBal >= amount:
                    taxed_Money = amount - tax
                    embed.set_thumbnail(url=beneficiaryData[1])
                    embed.add_field(
                        name=f"Beneficiary `{beneficiary}` ({beneficiaryData[0]}) will receive",
                        value=taxed_Money,
                        inline=True,
                    )
                    embed.add_field(
                        name="You will pay",
                        value=f"{tax} (13%) **in taxes**",
                        inline=False,
                    )

                    await interaction.followup.send(embed=embed, view=Paybtn(
                        connection1=conn,
                        connection2=conn2,
                        cursor2=cursor2,
                        beneficiary=beneficiary,
                        taxed_Money=taxed_Money,
                        tax=tax,
                        reason=reason
                    ))
                else:
                    await interaction.followup.send("Insufficient funds!", ephemeral=True)
            else:
                await interaction.followup.send("Beneficiary does not exist!", ephemeral=True)
        elif beneficiary[:2] == "PA" or beneficiary[:2] == "<@":
            if beneficiary[:2] == "PA":
                beneficiaryId = beneficiary[2:]
            else:
                beneficiaryId = beneficiary[2:][:-1]
                __import__('pprint').pprint(beneficiaryId)

            if beneficiary == interaction.user.id:
                await interaction.followup.send("You cannot send money to yourself!")
            cursor.execute(f"SELECT balance FROM accounts WHERE userId = {beneficiaryId}")
            beneficiaryData = cursor.fetchone()
            if beneficiaryData:
                if senderBal >= amount:
                    taxed_Money = amount - tax
                    embed.add_field(
                        name=f"Beneficiary `PA{beneficiaryId}` will receive",
                        value=taxed_Money,
                        inline=True,
                    )
                    embed.add_field(
                        name="You will pay",
                        value=f"{tax} (13%) **in taxes**",
                        inline=False,
                    )

                    await interaction.followup.send(embed=embed, view=Paybtn(
                        connection1=conn,
                        connection2=conn2,
                        cursor2=cursor2,
                        beneficiary=beneficiaryId,
                        taxed_Money=taxed_Money,
                        tax=tax,
                        reason=reason
                    ))

                else:
                    await interaction.followup.send("Insufficient funds!", ephemeral=True)
            else:
                await interaction.followup.send("This PA doesn't exist!", ephemeral=True)

        else:
            await interaction.followup.send("Beneficiary does not exist!", ephemeral=True)

    @command(
        name="request-affiliation",
        description="Ask to join an organization"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def requestAffiliation(self, interaction:discord.Interaction, organization_id:str, message:str = None):
        class Acceptbtn(discord.ui.View):
            def __init__(self, *, timeout=None, organization_id:str, member:str):
                self.organization_id = organization_id
                self.member = member 
                super().__init__(timeout=timeout)
            @discord.ui.button(label="Accept",style=discord.ButtonStyle.green)
            async def accept(self,interaction:discord.Interaction, button:discord.ui.Button):
                conn = sqlite3.connect('organizations.db')
                cursor = conn.cursor()
                cursor.execute("SELECT members FROM organizations WHERE id = ?", (self.organization_id,))
                output = cursor.fetchone()[0]
                members = literal_eval(output)
                members.append(self.member)
                cursor.execute(f"UPDATE organizations SET members = '{members}' WHERE id = ?", (self.organization_id,))
                conn.commit()
                conn.close()
                await interaction.response.send_message("Accepted.")

        connOrg = sqlite3.connect('organizations.db')
        cursorOrg = connOrg.cursor()
        await interaction.response.defer(thinking=True)
        cursorOrg.execute("SELECT owner,name FROM organizations WHERE id = ?", (organization_id,))
        output = cursorOrg.fetchone()
        user = interaction.client.get_user(output[0])
        embed = discord.Embed(
           color=3066993,
           title=f"<@{interaction.user.id}> wants to join your organization `{organization_id}` ({output[1]})",
        )
        embed.add_field(
            name="Custom message:",
            value=message,
            inline=False,
        ) 
        await user.send(embed=embed, view=Acceptbtn(organization_id=organization_id, member=interaction.user.id))
        await interaction.followup.send("Request sent!", ephemeral=True)
        connOrg.close()
    
    @command(
            name="helps",
            description="Help for /account commands"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def help(self, interaction:discord.Interaction):
        embed = discord.Embed()
        embed.set_author(
            name="T-Bank help",
        )
        embed.add_field(
            name="/account view",
            value="View your own or others' accounts",
            inline=False,
        )
        embed.add_field(
            name="/account open",
            value="Creates your own personal account",
            inline=False,
        )
        embed.add_field(
            name="/account send",
            value="Send money to an organization or a PA via your own account",
            inline=False,
        )
        embed.add_field(
            name="/account request-affiliation",
            value="Send a request to join an organization",
            inline=False,
        )
        await interaction.response.send_message(embed=embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(Accounts(bot), guild=discord.Object(id=server_id))
