# organization.py  
## this shall handle all things about opening, removing, and moderating organizations 
import discord
import random
import math
import os
import sqlite3
import string
import time
import datetime
import requests
import asyncio
from discord import app_commands, Embed, ui
from misc.rover import Rover
from misc.imgbb import Imgbb
from misc.paginator import Pagination
from discord.utils import get, format_dt
from discord.ext import commands
from discord.ext.commands import GroupCog
from discord.app_commands import Group, command
from dotenv import load_dotenv
from typing import Literal
from ast import literal_eval

server_id = int(os.getenv("SERVER_ID"))
rover = Rover(str(os.getenv("ROVER")), server_id)
imgbb = Imgbb(str(os.getenv("IMGBB")))

#########
#########
#########
#########
# ABANDON ALL HOPE, YE WHO ENTER HERE
#########
#########
#########
#########
#########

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
        return placeholderImg 

class RemoveMemberDropdown(discord.ui.Select):
    def __init__(self, *, organization_id:str, members:any):
        self.organization_id = organization_id
        self.members = members[0]
        options = []
        __import__('pprint').pprint(members)
        for member in members[0]:
            __import__('pprint').pprint(member)
            options.append(discord.SelectOption(label=str("PA"+str(member)), value=member))

        super().__init__(placeholder='Choose a member', min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        if int(self.values[0]) == interaction.user.id:
            await interaction.response.send_message("You cannot remove yourself!")
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        __import__('pprint').pprint(self.members)
        self.members.remove(int(self.values[0]))
        __import__('pprint').pprint(self.members)
        cursor.execute("UPDATE organizations SET members = ? WHERE id = ?", (str(self.members), self.organization_id,))
        conn.commit()
        conn.close()

class RemoveMember(discord.ui.View):
    def __init__(self, *, organization_id:str, members: any):
        super().__init__()
        self.add_item(RemoveMemberDropdown(organization_id=organization_id, members=members))

class EditOrgIcon(discord.ui.Modal, title='Editing your icon'):
    def __init__(self, organization_id):
        self.organization_id = organization_id
        super().__init__()
    images = discord.ui.Label(
            text='New icon',
            description='Upload your new icon. Images ONLY.',
            component=discord.ui.FileUpload(
                max_values=1,
                custom_id='report_images',
                required=True,
            ),
        )
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        __import__('pprint').pprint(self.images.component.values[0].url)
        uploaded = await imgbb.upload(self.images.component.values[0].url)
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        cursor.execute(f"UPDATE organizations SET icon = ? WHERE id=?", (uploaded["data"]["url"], self.organization_id,))
        conn.commit()
        conn.close()
        await interaction.followup.send("Updated!")

class EditOrgName(discord.ui.Modal, title='Editing your name'):
    def __init__(self, organization_id):
        self.organization_id = organization_id
        super().__init__()

    user = ui.TextInput(label='New name', placeholder="Militaires Sans Frontières", style=discord.TextStyle.short)
    async def on_submit(self, interaction: discord.Interaction):
        if len(self.user.value) > 100:
            await interaction.response.send_message("Over 100 characters!")
            return
        await interaction.response.defer(thinking=True)
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        cursor.execute(f"UPDATE organizations SET name = ? WHERE id=?", (self.user.value, self.organization_id,))
        conn.commit()
        conn.close()
        await interaction.followup.send("Updated!")

class EditOrgIconButton(discord.ui.Button):
    def __init__(self, *, organization_id:str):
        self.organization_id = organization_id
        super().__init__(style=discord.ButtonStyle.gray, emoji="<:Icon:1490652598146170920>")

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(EditOrgIcon(self.organization_id))
        
class EditOrgNameButton(discord.ui.Button):
    def __init__(self, *, organization_id:str):
        self.organization_id = organization_id
        super().__init__(style=discord.ButtonStyle.gray, emoji="<:WRI:1490654892069617857>")

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(EditOrgName(self.organization_id))

class RemoveOrgMemberButton(discord.ui.Button):
    def __init__(self, *, organization_id: str, members: any):
        self.organization_id = organization_id
        self.members = members 
        super().__init__(style=discord.ButtonStyle.gray, emoji="<:Delete:1490666980917641226>")

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(view=RemoveMember(organization_id=self.organization_id, members=self.members), ephemeral=True)

class ManageOrg(ui.LayoutView):
    def __init__(self, *, members:any, icon:str, organization_id:str, organization_name:str) -> None:
        super().__init__(timeout=None)
        self.thumbnail = ui.Thumbnail(media=icon)
        
        self.title = ui.TextDisplay("# " + organization_name)
        self.member = ui.TextDisplay(f"Remove a member")
        self.name = ui.TextDisplay(f"Change organization name")
        self.icon = ui.TextDisplay(f"Change organization icon")

        self.editNameButton = EditOrgNameButton(organization_id=organization_id) 
        self.editIconButton = EditOrgIconButton( organization_id=organization_id) 
        self.remove = RemoveOrgMemberButton(organization_id=organization_id, members=members) # plugging in name here so i dont have to mess with more SQL its tiring

        self.titleSection= ui.Section(self.title, accessory=self.thumbnail)
        self.nameEdit = ui.Section(self.name, accessory=self.editNameButton)
        self.iconEdit = ui.Section(self.icon, accessory=self.editIconButton)
        self.memberRemove = ui.Section(self.member, accessory=self.remove)

        self.separator = ui.Separator(visible=True)

        container = ui.Container(
            self.titleSection,
            self.separator,
            self.nameEdit,
            self.separator,
            self.iconEdit,
            self.separator,
            self.memberRemove,
            self.separator
        )
        self.add_item(container)

class Actions(ui.ActionRow):
    def __init__(self, view: 'Actions', organization_id:str, organization_name:str) -> None:
        self.organization_id = organization_id
        self.organization_name = organization_name
        self.__view = view
        super().__init__()

    @ui.button(label='View members', style=discord.ButtonStyle.gray, emoji="<:Users:1490641118675603627>")
    async def viewMembers(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        cursor.execute(f"SELECT * FROM organizations WHERE id=?", (self.organization_id,))
        organization = cursor.fetchone()
        members = literal_eval(organization[5])
        async def get_page(page: int):
            index = 0
            L = 10
            emb = discord.Embed(title=f"Members of {self.organization_name}", description="")
            offset = (page-1) * L
            for user in members[offset:offset+L]:
                emb.description += f"<@{user}>\n"
            emb.set_author(name=f"Requested by {interaction.user}")
            n = Pagination.compute_total_pages(len(members), L)
            emb.set_footer(text=f"Page {page} of {n}")
            return emb, n

        await Pagination(interaction, get_page).navegate()
        conn.close()

    @ui.button(label='Manage organization', style=discord.ButtonStyle.gray, emoji="<:ManageServerRoles:1490661474752921622>")
    async def manageOrg(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        cursor.execute(f"SELECT * FROM organizations WHERE id=?", (self.organization_id,))
        output = cursor.fetchone()
        members = literal_eval(output[5]),
        if interaction.user.id != output[4]:
            await interaction.response.send_message("This action is available only to the organization owner!", ephemeral=True)
            return
        await interaction.response.send_message(view=ManageOrg(
            members=members,
            icon=output[2],
            organization_name=self.organization_name,
            organization_id=self.organization_id
            ), ephemeral=True)



class Balance(ui.LayoutView):
    def __init__(self, *, name:str, account:str, balance:int, owner:int, members:int, icon:str) -> None:
        super().__init__(timeout=None)
        self.thumbnail = ui.Thumbnail(media=icon)
        self.title = ui.TextDisplay(f"## <:Manage:1490420763264679957> {name} `{account}`")
        self.balance= ui.TextDisplay(f"<:Balance:1490435586094403715> `{account}` has **{balance}**N$")
        self.info= ui.TextDisplay(f"- This organization has **{members} members**\n- This organization is owned by **<@{owner}>**")
        self.tip= ui.TextDisplay(f"-# TIP: All command groups have help commands. Lost? Run /organization help")
        self.separator = ui.Separator(visible=True)
        self.buttons = Actions(self, account, name) # plugging in name here so i dont have to mess with more SQL its tiring
        self.section = ui.Section(self.title, accessory=self.thumbnail)

        container = ui.Container(
            self.section,
            self.separator,
            self.balance,
            self.info,
            self.buttons,
            self.separator,
            self.tip
        )
        self.add_item(container)


class Dropdown(discord.ui.Select):
    def __init__(self, *, organizations:any):
        options = []
        for organization in organizations:
            options.append(discord.SelectOption(label=str(organization[0]), description=str(organization[1]), value=organization[1]))

        super().__init__(placeholder='Choose an organization', min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        cursor.execute("SELECT name,id,icon,balance,owner,members FROM organizations WHERE id = ?", (self.values[0],))
        organization = cursor.fetchone()
        conn.close()
        if not organization:
            await interaction.response.send_message("Organization not found.", ephemeral=True)
            return
        await interaction.response.send_message(view=Balance(
            name=organization[0],
            account=organization[1],
            balance=organization[3],
            owner=organization[4],
            members=len(literal_eval(organization[5])),
            icon=organization[2]
        ), allowed_mentions=None)

class DropdownPay(discord.ui.Select):
    def __init__(self, *, organizations:any, beneficiary:str, amount:int, reason:str):
        self.beneficiary = beneficiary
        self.amount = amount
        self.reason = reason
        options = []
        for organization in organizations:
            options.append(discord.SelectOption(label=str(organization[0]), description=str(organization[1]), value=organization[1]))

        super().__init__(placeholder='Choose an organization to pay as', min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        if self.beneficiary == self.values[0]:
            await interaction.followup.send("You cannot send money to the same org!")
            return

        class Paybtn(discord.ui.View):
            def __init__(self, *, timeout=180, connection:any, connection2:any, cursor:any, cursor2:any, beneficiary:str, taxed_Money:int, tax:int, reason:str, sender:str):
                self.connection = connection
                self.connection2 = connection2
                self.cursor2 = cursor2
                self.beneficiary = beneficiary
                self.taxed_Money = taxed_Money
                self.tax = tax
                self.reason = reason
                self.sender = sender
                super().__init__(timeout=timeout)
            @discord.ui.button(label="Pay",style=discord.ButtonStyle.green)
            async def pay(self,interaction:discord.Interaction, button:discord.ui.Button):
                cursor = self.connection.cursor() #pa
                button.disabled=True
                if self.beneficiary == self.sender:
                    await interaction.response.send_message("You cannot send money to the same org!")
                    return

                if self.beneficiary[:2] == "PA":
                    cursor.execute(f"UPDATE accounts SET balance = balance + {self.taxed_Money} WHERE userId = {self.beneficiary[2:]}")
                    self.cursor2.execute(f"UPDATE organizations SET balance = balance + {self.tax} WHERE id = 'NFO0000000000000000'")
                    self.cursor2.execute(f"UPDATE organizations SET balance = balance - {self.tax + self.taxed_Money} WHERE id = '{self.sender}'")
                    embed = discord.Embed(
                        color=2806898,
                        title=f"{self.taxed_Money} paid to {self.beneficiary}",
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
                        value=f"```\nReason: \"{self.reason}\"\n\n{self.sender} +=({self.taxed_Money})=> {self.beneficiary}\n---\n{self.sender} +=({self.tax})=> NFO0000000000000000\n```",
                        inline=True,
                    )
                    await interaction.response.send_message(embed=embed)
                    audit = interaction.client.get_channel(1490434752958959657)
                    await audit.send(embed=embed)
                    self.connection2.commit()
                    self.connection2.close()
                    self.connection.commit()
                    self.connection.close()
                else:
                    self.cursor2.executescript(f"""
                        UPDATE organizations SET balance = balance + {self.taxed_Money} WHERE id = '{self.beneficiary}';
                        UPDATE organizations SET balance = balance - {self.taxed_Money + self.tax} WHERE id = '{self.sender}';
                        UPDATE organizations SET balance = balance + {self.tax} WHERE id = 'NFO0000000000000000';
                    """)
                    
                    embed = discord.Embed(
                        color=2806898,
                        title=f"{self.taxed_Money} paid to {self.beneficiary}",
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
                        value=f"```\nReason: \"{self.reason}\"\n\n{self.sender} +=({self.taxed_Money})=> {self.beneficiary}\n---\n{self.sender} +=({self.tax})=> NFO0000000000000000\n```",
                        inline=True,
                    )
                    await interaction.response.send_message(embed=embed)
                    audit = interaction.client.get_channel(1490434752958959657)
                    await audit.send(embed=embed)
                    self.connection2.commit()
                    self.connection2.close()

        taxes = {
            "NFO": 0.05,
            "FTO": 0.08
        }
        conn = sqlite3.connect('organizations.db')
        conn2 = sqlite3.connect('personalAccounts.db')
        cursor = conn.cursor()
        cursor2 = conn2.cursor()
        cursor.execute("SELECT balance FROM organizations WHERE id = ?", (self.values[0],))
        senderBal = cursor.fetchone()[0]
        tax = int(self.amount*taxes[self.values[0][:3]])
        embed = discord.Embed(
            color=15105570,
            title=f"You are about to pay {self.amount}N$ PBT",
        )
        embed.set_author(
            name="T-Bank warning",
            icon_url="https://github.com/allthingslinux/tux/blob/3bc35fa89cc43e450f6d4402c9df5ece338e53db/assets/emojis/warn.png?raw=true",
        )
        embed.set_footer(
            text="TIP: Organizations have a lower outgoing tax than PAs",
        )
        if self.beneficiary[:3] in ["FTO","NFO"]:
            cursor.execute(f"SELECT name,icon,balance FROM organizations WHERE id=?",(self.beneficiary,))
            beneficiaryData = cursor.fetchone()
            if beneficiaryData:
                if senderBal >= self.amount:
                    taxed_Money = self.amount - tax
                    embed.set_thumbnail(url=beneficiaryData[1])
                    embed.add_field(
                        name=f"Beneficiary `{self.beneficiary}` ({beneficiaryData[0]}) will receive",
                        value=taxed_Money,
                        inline=True,
                    )
                    embed.add_field(
                        name="You will pay",
                        value=f"{tax} ({100*taxes[self.values[0][:3]]}%) **in taxes**",
                        inline=False,
                    )

                    await interaction.followup.send(embed=embed, view=Paybtn(
                        connection=conn2,
                        connection2=conn,
                        cursor=cursor2,
                        cursor2=cursor,
                        beneficiary=self.beneficiary,
                        taxed_Money=taxed_Money,
                        tax=tax,
                        reason=self.reason,
                        sender=self.values[0]
                    ))

                else:
                    __import__('pprint').pprint(senderBal)
                    __import__('pprint').pprint(self.amount)
                    await interaction.followup.send("Insufficient funds!", ephemeral=True)
            else:
                await interaction.followup.send("Beneficiary does not exist!", ephemeral=True)
        elif self.beneficiary[:2] == "PA" or self.beneficiary[:2] == "<@":
            if self.beneficiary[:2] == "PA":
                beneficiaryId = int(self.beneficiary[2:])
            else:
                beneficiaryId = int(self.beneficiary[2:][:-1])
                __import__('pprint').pprint(beneficiaryId)

            cursor2.execute(f"SELECT balance FROM accounts WHERE userId=?",(beneficiaryId,))
            beneficiaryData = cursor2.fetchone()
            if beneficiaryData:
                if senderBal >= self.amount:
                    taxed_Money = self.amount - tax
                    embed.add_field(
                        name=f"Beneficiary `PA{beneficiaryId}` will receive",
                        value=taxed_Money,
                        inline=True,
                    )
                    embed.add_field(
                        name="You will pay",
                        value=f"{tax} ({100*taxes[self.values[0][:3]]}%) **in taxes**",
                        inline=False,
                    )

                    await interaction.followup.send(embed=embed, view=Paybtn(
                        connection=conn2, 
                        connection2=conn,
                        cursor=cursor2,
                        cursor2=cursor,
                        beneficiary="PA"+str(beneficiaryId),
                        taxed_Money=taxed_Money,
                        tax=tax,
                        reason=self.reason,
                        sender=self.values[0]
                    ))

                else:
                    await interaction.followup.send("Insufficient funds!", ephemeral=True)
            else:
                await interaction.followup.send("Beneficiary does not exist!", ephemeral=True)

class DropdownView(discord.ui.View):
    def __init__(self, *, organizations:any):
        super().__init__()
        self.add_item(Dropdown(organizations=organizations))

class DropdownViewPay(discord.ui.View):
    def __init__(self, *, organizations:any, beneficiary:str, amount:int, reason:str):
        super().__init__()
        self.add_item(DropdownPay(organizations=organizations, beneficiary=beneficiary,amount=amount,reason=reason))

class Organizations(GroupCog, group_name="organization", group_description="Account management"):
    def __init__(self, bot):
        self.bot = bot

    @command(
        name="create",
        description="Create an organization"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    @app_commands.describe(name='Max 100 characters')
    async def createOrg(self, interaction:discord.Interaction, org_type: Literal["FTO", "NFO"], name:str, icon:discord.Attachment):
        pricing = {
            "FTO": 250,
            "NFO": 100
        }
        await interaction.response.defer(thinking=True, ephemeral=True)
        if len(name) >= 100:
            await interaction.followup.send("The name of the organization is too long!\nYou have used {len(name)} out of 100 characters.")

        random_number = ''.join(random.choices(string.digits, k=16))
        uploaded = await imgbb.upload(icon.url)

        warning = discord.Embed(
            color=15844367,
            title="Warning",
            description=f"You are about to create an organization. A total of **{pricing[org_type]}**N$ will be removed from your PA.",
        )
        warning.set_author(
            name="T-Bank",
            icon_url="https://github.com/allthingslinux/tux/blob/3bc35fa89cc43e450f6d4402c9df5ece338e53db/assets/emojis/warn.png?raw=true",
        )
        warning.add_field(
            name="Name",
            value=name,
            inline=True,
        )
        class Buttons(discord.ui.View):
            def __init__(self, *, timeout=180):
                super().__init__(timeout=timeout)

            @discord.ui.button(label="Confirm",style=discord.ButtonStyle.green, emoji="✅")
            async def confirm(self,interaction:discord.Interaction, button:discord.ui.Button):
                conn = sqlite3.connect('organizations.db')
                cursor = conn.cursor()

                connPa = sqlite3.connect('personalAccounts.db')
                cursor2 = connPa.cursor()

                cursor2.execute(f"SELECT balance FROM accounts WHERE userId={interaction.user.id}")
                balance = cursor2.fetchone()[0]
                if balance < pricing[org_type]:
                    await interaction.response.send_message(f"You lack the necessary funds to open an organization. You need {pricing[org_type]-balance} more to create this organization type.")
                    return

                cursor2.execute(f"UPDATE accounts SET balance = balance - {pricing[org_type]} WHERE userId={interaction.user.id}")
                cursor.execute(f"UPDATE organizations SET balance = balance + {pricing[org_type]} WHERE id='NFO0000000000000000'")
                connPa.commit()
                connPa.close()

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS "organizations" (
	             "name"	TEXT NOT NULL UNIQUE,
	             "id"	TEXT NOT NULL UNIQUE,
                 "icon" TEXT,
	             "balance"	INTEGER,
	             "owner"	INTEGER,
	             "members"	TEXT,
	             "flags"	TEXT,
	             "highranks"	TEXT
                );""")

                cursor.execute(f"INSERT INTO organizations (name,id,icon,balance,owner,members,highranks) VALUES (?,?,?,?,?,?,?)", (name, org_type+random_number, uploaded["data"]["url"], 0, interaction.user.id, str([interaction.user.id]), "[]"))
                conn.commit()
                embed = discord.Embed(
                    color=3066993,
                    title=f"Organization account `{org_type}{random_number}` has been opened!",
                    description="You may now:\n- Accept requests from PAs to join your organization and pay them\n- receive and send Nowhereville Dollars as your organization\n- enjoy a smaller tax when paying as your organization\n- participate in handouts",
                )
                embed.set_author(
                    name="Organization created",
                    icon_url="https://github.com/allthingslinux/tux/blob/3bc35fa89cc43e450f6d4402c9df5ece338e53db/assets/emojis/tux_success.png?raw=true",
                )
                embed.set_footer(
                    text="Fraudulent actions will add restrictions to your account!",
                )
                await interaction.response.send_message(embed=embed)
                embed.description = None
                audit = interaction.client.get_channel(1490434752958959657)
                await audit.send(embed=embed)
                conn.close()
                
        await interaction.followup.send("Alert!", embed=warning, view=Buttons())
    
    @command(
        name="view",
        description="View organizations and their balance."
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def viewOrg(self, interaction:discord.Interaction, organization_id:str = None):
        await interaction.response.defer(thinking=True)
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        if organization_id:
            cursor.execute(f"SELECT * FROM organizations WHERE id=?", (organization_id,))
            organization = cursor.fetchone()
            if organization:
                await interaction.followup.send(view=Balance(
                    name=organization[0],
                    account=organization[1],
                    balance=organization[3],
                    owner=organization[4],
                    members=len(literal_eval(organization[5])),
                    icon=organization[2]
                ))
            else:
                await interaction.followup.send(f"Organization `{organization_id}` not found!", ephemeral=True)
        else:
            cursor.execute(f"SELECT * FROM organizations WHERE members LIKE '%{interaction.user.id}%'")
            output = cursor.fetchall()
            if output != []:
                await interaction.followup.send(view=DropdownView(organizations=output), ephemeral=True)
            else:
                await interaction.followup.send("You have no organizations!")

    @command(
        name="send",
        description="Send money to an account as an organization"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def sendMoneyOrg(self, interaction:discord.Interaction, beneficiary:str, amount:int, reason:str):
        if amount <= 0:
            await interaction.response.send_message("You cannot send null values!", ephemeral=True)
            return
        await interaction.response.defer(thinking=True,ephemeral=True)
        conn = sqlite3.connect('organizations.db')
        cursor = conn.cursor()
        cursor.execute(f"SELECT * FROM organizations WHERE owner = {interaction.user.id}")
        output = cursor.fetchall()
        if output != []:
            await interaction.followup.send(view=DropdownViewPay(organizations=output, beneficiary=beneficiary, amount=amount, reason=reason))
        else:
            await interaction.followup.send("You have no organizations!")

        if beneficiary[:3] in ["FTO", "NFO"]:
            conn = sqlite3.connect('personalAccounts.db')
            cursor = conn.cursor()
            conn2 = sqlite3.connect('organizations.db')
            cursor2 = conn2.cursor()

            cursor.execute(f"SELECT balance FROM accounts WHERE userId={interaction.user.id}")
            cursor2.execute(f"SELECT name,icon,balance FROM organizations WHERE id=?",(beneficiary,))
            senderBal = cursor.fetchone()[0]
            beneficiaryData = cursor2.fetchone()
            if beneficiaryData:
                if senderBal >= amount:
                    tax = int(amount*0.13)
                    taxed_Money = amount - tax

                    embed = discord.Embed(
                        color=15105570,
                        title=f"You are about to pay {amount}N$ PBT",
                    )
                    embed.set_thumbnail(url=beneficiaryData[1])
                    embed.set_author(
                        name="T-Bank warning",
                        icon_url="https://github.com/allthingslinux/tux/blob/3bc35fa89cc43e450f6d4402c9df5ece338e53db/assets/emojis/warn.png?raw=true",
                    )
                    embed.set_footer(
                        text="TIP: Organizations have a lower outgoing tax than PAs",
                    )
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

    @command(
            name="help",
            description="Help for /organization commands"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def helpOrg(self, interaction:discord.Interaction):
        embed = discord.Embed()
        embed.set_author(
            name="T-Bank help",
        )
        embed.add_field(
            name="/organization view",
            value="View your own or other organizations",
            inline=False,
        )
        embed.add_field(
            name="/organization create",
            value="Create your own organization",
            inline=False,
        )
        embed.add_field(
            name="/organization send",
            value="Send money to an organization or a PA via an organization you own",
            inline=False,
        )
        embed.add_field(
            name="/organization list",
            value="List existing organizations",
            inline=False,
        )
        await interaction.response.send_message(embed=embed)
    
    @command(
        name="list",
        description="List registered organizations"
    )
    @app_commands.guilds(discord.Object(id=server_id))
    async def list(self, interaction: discord.Interaction):
        async def get_page(page: int):
            conn = sqlite3.connect('organizations.db')
            cursor = conn.cursor()
            cursor.execute("SELECT name,id FROM organizations;")
            orgs = cursor.fetchall()
            emb = discord.Embed(title="List of registered organizations", description="")
            L = 10
            offset = (page-1) * L
            for org in orgs[offset:offset+L]:
                emb.description += f"- {org[0]} `{org[1]}`\n"
            emb.set_author(name=f"Requested by {interaction.user}")
            n = Pagination.compute_total_pages(len(orgs), L)
            emb.set_footer(text=f"Page {page} from {n}")
            return emb, n

        await Pagination(interaction, get_page).navegate()

async def setup(bot: commands.Bot):
    await bot.add_cog(Organizations(bot), guild=discord.Object(id=server_id))
