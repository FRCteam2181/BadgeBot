import os
import discord
import json
from discord.ext import commands
from dotenv import load_dotenv

BADGES = ["Basic", "Hours", "Events", "Leadership", "CAD", "Build", "Electrical", "Programming", "Business", "Safety/FMEA", "Scouting/Strategy", "Media"]
LEVELS = ["1", "2", "3", "4"]

DATA_FILE = "badge_data.json"

def normalize_badge(raw_badge:str) -> str | None:
    for b in BADGES:
        if b.lower() == raw_badge.lower():
            return b
    return None

def load_badge_data() -> dict:
    if not os.path.isfile(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return{}

def write_badge_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def save_badge_data(user_id: int, username: str, 
                    nickname: str | None, badge_type: str, 
                    badge_level: str) -> str:

    data = load_badge_data()
    user_key = str(user_id)

    if user_key not in data:
        data[user_key] = {
            "username": username,
            "nickname": nickname,
            "badges": []
        }
    else:
        data[user_key]["username"] = username
        data[user_key]["nickname"] = nickname

    new_badge = {
        "badge_type": badge_type,
        "level": badge_level
    }

    if new_badge not in data[user_key]["badges"]:
        data[user_key]["badges"].append(new_badge)
        write_badge_data(data)
        return "new"
    return "repeat"

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    print("Bot is ready!")

@bot.event 
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"Missing required argument (`{error.param.name}`). Run `!info` for usage.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("Invalid argument (for example, check the `@user` mention). Run `!info` for usage.")
    elif isinstance(error, commands.CommandNotFound):
        return
    else:
        raise error

    
@bot.command()
async def hello(ctx):
    await ctx.send("Hello!")

@bot.command()
async def info(ctx):
    badges_str = ", ".join(BADGES)
    levels_str = ", ".join(LEVELS)
    await ctx.send(
        "**Badges available:** f{badges_str}\n" \
        "**Levels available:** f{levels_str}\n" \
        "\n" \
        "For each command the `[@user]` is optional, if not done will apply the command to yourself.\n" 
        "The `[badge]` and `[level]` are not. \n\n" \
        "`!info` ----------------------------------------- Gives list of commands and badges \n" \
        "`!badges [@user]` ------------------------------- See list of badges \n" \
        "`!badge_completed [badge] [level] [@user]` ------ Add a badge to a user \n" \
        "`!remove_badge [badge] [level] [@user]` --------- Remove a badge from a user \n"
        "`!export_list` ---------------------------------- Export `badge_data.json`"
    )

@bot.command()
async def badges(ctx, member: discord.Member = None):

    if member == None:
        member = ctx.author

    if not os.path.isfile("badge_data.json"):
        await ctx.send("No badge data file exists yet. Log a badge first.")
        return

    data = load_badge_data()
    member_key = str(member.id)

    if member_key in data:
        lines = [f"{b['badge_type']} {b['level']}" for b in data[member_key]["badges"]]
        await ctx.send(f"**Badges for {member.display_name}:**\n" + "\n".join(lines))
    else:
        await ctx.send(f"{member.display_name} does not have any badges yet.")

@bot.command()
async def badge_completed(ctx, badgetype: str, badgelevel: str, member: discord.Member = None):

    if member is None:
        member = ctx.author

    normalized = normalize_badge(badgetype)
    if normalized is None:
        await ctx.send(f"Invalid badge `{badgetype}`. Run `!info` to see valid badges.")
        return

    if badgelevel not in LEVELS:
        await ctx.send(f"Invalid level `{badgelevel}`. Valid levels: {', '.join(LEVELS)}.")
        return

    status = save_badge_data(member.id, member.name, member.nick, normalized, badgelevel)

    if status == "new":
        await ctx.send(f'{member.display_name} has earned {normalized}  level {badgelevel}.')
    else:
        await ctx.send(f"{member.name} has already earned {normalized} level {badgelevel}.")

@bot.command()
async def remove_badge(ctx, badgetype: str, badgelevel: str, member: discord.Member = None):

    if member is None:
        member = ctx.author

    if not os.path.isfile(DATA_FILE):
        await ctx.send("No badge data file exists yet.")
        return

    normalized = normalize_badge(badgetype) or badgetype
    data = load_badge_data()
    member_key = str(member.id)

    if member_key not in data:
        await ctx.send("User not in list; add a badge to the user first.")
        return
    
    badge_to_remove = {
        "badge_type": badgetype,
        "level": badgelevel
    }

    if badge_to_remove in data[member_key]["badges"]:
        data[member_key]["badges"].remove(badge_to_remove)
        write_badge_data(data)
        await ctx.send(f"Removed {normalized} level {badgelevel} from {member.display_name}.")
    else:
        await ctx.send(f"{member.display_name} does not have {normalized} level {badgelevel}.")

@bot.command()
async def export_list(ctx):
    if not os.path.isfile('badge_data.json'):
        await ctx.send("No badge data file exists yet to export.")
        return

    await ctx.send(file=discord.File('badge_data.json'))

if __name__ == "__main__":
    if not DISCORD_TOKEN:
        raise RuntimeError("DISCORD_TOKEN is not set in environment")
    bot.run(DISCORD_TOKEN)