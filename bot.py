import discord
from discord.ext import commands
import asyncio
import json
import os
import random

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(
    command_prefix=["owo ", "Owo ", "OWO ", "w ", "W ", "!"],
    intents=intents,
    case_insensitive=True,
    help_command=None
)

DATA_FILE = "economy.json"

# Replace these with your custom Discord server emoji IDs if you upload them (e.g., "<:cowoncy:123456789>")
COWONCY = "💳"
SPIN_GIF = "🎰"

# Slot symbols & multipliers
SLOT_ITEMS = [
    {"emoji": "🍆", "mult": 1},
    {"emoji": "❤️", "mult": 2},
    {"emoji": "🍒", "mult": 3},
    {"emoji": "💵", "mult": 4},
    {"emoji": "💎", "mult": 10},
]

# Hunt animals by rarity
ANIMALS = {
    "common": {"name": "Common", "value": 10, "list": ["🐁", "🐇", "🐓", "🐿️", "🦔"]},
    "uncommon": {"name": "Uncommon", "value": 35, "list": ["🦊", "🦌", "🐺", "🐗", "🦝"]},
    "rare": {"name": "Rare", "value": 120, "list": ["🦁", "🐯", "🐻", "🐼", "🐨"]},
    "epic": {"name": "Epic", "value": 500, "list": ["🦄", "🐉", "🦖", "🦈", "🦅"]},
    "mythic": {"name": "Mythic", "value": 2500, "list": ["🔥", "👾", "👑", "🛸", "💎"]}
}

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def get_user(user_id):
    data = load_data()
    uid = str(user_id)
    if uid not in data or isinstance(data[uid], int):
        old_bal = data[uid] if isinstance(data.get(uid), int) else 0
        data[uid] = {"cash": old_bal, "zoo": {}}
        save_data(data)
    return data[uid]

def update_cash(user_id, amount):
    data = load_data()
    user = get_user(user_id)
    user["cash"] = max(0, user["cash"] + amount)
    data[str(user_id)] = user
    save_data(data)

def parse_bet(amount_str, bal):
    if amount_str.lower() == "all":
        return min(bal, 250000)
    if amount_str.lower() == "half":
        return max(1, min(bal // 2, 250000))
    if amount_str.isdigit():
        return int(amount_str)
    return None

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

# ==================== ECONOMY COMMANDS ====================

@bot.command(aliases=["bal", "money"])
async def cash(ctx):
    user = get_user(ctx.author.id)
    await ctx.send(f"{COWONCY} | **{ctx.author.display_name}**, you currently have **{user['cash']:,}** cowoncy!")

@bot.command()
@commands.cooldown(1, 86400, commands.BucketType.user)
async def daily(ctx):
    reward = random.randint(500, 1500)
    update_cash(ctx.author.id, reward)
    await ctx.send(f"🎁 | **{ctx.author.display_name}**, you claimed your daily {COWONCY} **{reward:,}** cowoncy!")

@bot.command(aliases=["send"])
async def give(ctx, member: discord.Member, amount: str):
    if member.id == ctx.author.id or member.bot:
        return await ctx.send("❌ | You can't give cowoncy to yourself or a bot!")
    user = get_user(ctx.author.id)
    bet = parse_bet(amount, user["cash"])
    if not bet or bet <= 0 or bet > user["cash"]:
        return await ctx.send(f"❌ | **{ctx.author.display_name}**, you don't have enough cowoncy!")
    update_cash(ctx.author.id, -bet)
    update_cash(member.id, bet)
    await ctx.send(f"{COWONCY} | **{ctx.author.display_name}** sent **{bet:,}** cowoncy to **{member.display_name}**!")

# ==================== HUNT & ZOO COMMANDS ====================

@bot.command(aliases=["h"])
@commands.cooldown(1, 10, commands.BucketType.user)
async def hunt(ctx):
    user = get_user(ctx.author.id)
    if user["cash"] < 5:
        return await ctx.send(f"❌ | **{ctx.author.display_name}**, you need at least {COWONCY} **5** to hunt!")

    update_cash(ctx.author.id, -5)
    tier = random.choices(
        ["common", "uncommon", "rare", "epic", "mythic"],
        weights=[55, 25, 13, 5, 2],
        k=1
    )[0]
    animal = random.choice(ANIMALS[tier]["list"])

    data = load_data()
    u = get_user(ctx.author.id)
    u["zoo"][animal] = u["zoo"].get(animal, 0) + 1
    data[str(ctx.author.id)] = u
    save_data(data)

    await ctx.send(
        f"🌱 | **{ctx.author.display_name}** spent {COWONCY} **5** and caught a **{ANIMALS[tier]['name']}** {animal}!"
    )

@bot.command(aliases=["z"])
async def zoo(ctx):
    user = get_user(ctx.author.id)
    if not user["zoo"]:
        return await ctx.send(f"🌱 | **{ctx.author.display_name}**, your zoo is empty! Type `owo hunt` first.")
    items = [f"{k} `x{v}`" for k, v in user["zoo"].items() if v > 0]
    await ctx.send(f"🦁 | **{ctx.author.display_name}'s Zoo:**\n" + "  ".join(items))

@bot.command()
async def sell(ctx, target: str = "all"):
    data = load_data()
    user = get_user(ctx.author.id)
    if not user["zoo"]:
        return await ctx.send(f"❌ | **{ctx.author.display_name}**, you have no animals to sell!")

    total_earned = 0
    sold_count = 0
    for animal_emoji, count in list(user["zoo"].items()):
        if count <= 0:
            continue
        value = 10
        for tier_info in ANIMALS.values():
            if animal_emoji in tier_info["list"]:
                value = tier_info["value"]
                break
        total_earned += value * count
        sold_count += count
        user["zoo"][animal_emoji] = 0

    user["cash"] += total_earned
    data[str(ctx.author.id)] = user
    save_data(data)

    await ctx.send(
        f"{COWONCY} | **{ctx.author.display_name}** sold **{sold_count}** animals for {COWONCY} **{total_earned:,}** cowoncy!"
    )

# ==================== CASINO COMMANDS ====================

# 1. SLOTS (Matches your ___SLOTS___ screenshot)
@bot.command(aliases=["s", "slot"])
async def slots(ctx, amount: str = "1"):
    user = get_user(ctx.author.id)
    bet = parse_bet(amount, user["cash"])
    if not bet or bet <= 0 or bet > user["cash"]:
        return await ctx.send(f"❌ | **{ctx.author.display_name}**, you don't have enough cowoncy!")

    update_cash(ctx.author.id, -bet)

    results = random.choices(SLOT_ITEMS, weights=[35, 30, 20, 10, 5], k=3)
    s1, s2, s3 = results[0]["emoji"], results[1]["emoji"], results[2]["emoji"]

    def render_slots(c1, c2, c3, result_line=""):
        return (
            f"**`___SLOTS___`**\n"
            f"` ` {c1} {c2} {c3} ` ` **{ctx.author.display_name}** bet {COWONCY} **{bet:,}**\n"
            f"`|         |`\n"
            f"`|         |` {result_line}"
        )

    msg = await ctx.send(render_slots(SPIN_GIF, SPIN_GIF, SPIN_GIF))
    await asyncio.sleep(1.0)
    await msg.edit(content=render_slots(s1, SPIN_GIF, SPIN_GIF))
    await asyncio.sleep(0.8)
    await msg.edit(content=render_slots(s1, s2, SPIN_GIF))
    await asyncio.sleep(0.8)

    if s1 == s2 == s3:
        win = bet * results[0]["mult"]
        update_cash(ctx.author.id, win)
        outcome = f"and won {COWONCY} **{win:,}**!"
    else:
        outcome = "and won nothing... :c"

    await msg.edit(content=render_slots(s1, s2, s3, outcome))

# 2. COINFLIP
@bot.command(aliases=["cf"])
async def coinflip(ctx, amount: str = "1", side: str = "heads"):
    user = get_user(ctx.author.id)
    bet = parse_bet(amount, user["cash"])
    if not bet or bet <= 0 or bet > user["cash"]:
        return await ctx.send(f"❌ | **{ctx.author.display_name}**, you don't have enough cowoncy!")

    choice = "tails" if side.lower().startswith("t") else "heads"
    flip = random.choice(["heads", "tails"])

    if choice == flip:
        update_cash(ctx.author.id, bet)
        await ctx.send(
            f"🪙 | **{ctx.author.display_name}** spent {COWONCY} **{bet:,}** and chose **{choice}**...\n"
            f"The coin spins... **{flip}** and you won {COWONCY} **{bet * 2:,}**!"
        )
    else:
        update_cash(ctx.author.id, -bet)
        await ctx.send(
            f"🪙 | **{ctx.author.display_name}** spent {COWONCY} **{bet:,}** and chose **{choice}**...\n"
            f"The coin spins... **{flip}** and you lost it all... :c"
        )

# 3. BLACKJACK
@bot.command(aliases=["bj"])
async def blackjack(ctx, amount: str = "1"):
    user = get_user(ctx.author.id)
    bet = parse_bet(amount, user["cash"])
    if not bet or bet <= 0 or bet > user["cash"]:
        return await ctx.send(f"❌ | **{ctx.author.display_name}**, you don't have enough cowoncy!")

    update_cash(ctx.author.id, -bet)
    deck = [2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11] * 4
    random.shuffle(deck)

    player = [deck.pop(), deck.pop()]
    dealer = [deck.pop(), deck.pop()]

    def hand_val(hand):
        total = sum(hand)
        aces = hand.count(11)
        while total > 21 and aces:
            total -= 10
            aces -= 1
        return total

    def format_bj(hide_dealer=True, status=""):
        d_str = f"`[{dealer[0]}]` `[?]`" if hide_dealer else f"`{dealer}` (**{hand_val(dealer)}**)"
        p_str = f"`{player}` (**{hand_val(player)}**)"
        text = (
            f"🃏 | **{ctx.author.display_name}** bet {COWONCY} **{bet:,}** in Blackjack!\n"
            f"**Dealer:** {d_str}\n"
            f"**You:** {p_str}"
        )
        if status:
            text += f"\n\n{status}"
        return text

    if hand_val(player) == 21:
        win = int(bet * 2.5)
        update_cash(ctx.author.id, win)
        return await ctx.send(format_bj(False, f"🎉 **BLACKJACK!** You won {COWONCY} **{win:,}**!"))

    msg = await ctx.send(format_bj(True, "Type `hit` or `stand`!"))

    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel and m.content.lower() in ["hit", "h", "stand", "s"]

    while hand_val(player) < 21:
        try:
            reply = await bot.wait_for("message", timeout=25.0, check=check)
        except asyncio.TimeoutError:
            break

        if reply.content.lower() in ["hit", "h"]:
            player.append(deck.pop())
            if hand_val(player) > 21:
