'''
Latest lab copy of Pokepy. (v2.2.0) / Some v2.3 changes are applied here. make sure to check.
This copy is for the feature_display. This Lab copy is for wide testing for display updates.
Only display changes/testings to be done here.
'''
import matplotlib.pyplot as plt
import sys
import os
import time
import random
import rich
from rich.console import Console
from datetime import datetime, timedelta
import json
import traceback
import pygame
import matplotlib
import hashlib
import bcrypt
import stat
import sqlite3
import secrets
import string
matplotlib.use('Agg')  # use non-interactive backend
console = Console()


if getattr(sys, 'frozen', False):
    # Running as exe
    os.chdir(os.path.dirname(sys.executable))
else:
    # Running as .py in VS Code
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

CREATURE_CARDS = ['Pykagloo', 'Fireguard', 'Balbuzer',
                  'Spookie', 'Bloomey', "Arcdog", "Bunbun", "Tovolt"]  # Creature Cards

MISC_CARDS = []  # v2.x.x

PLAYER_TITLES = {
    1:  "Novice Collector",
    5:  "Apprentice Trader",
    10: "Card Enthusiast",
    15: "Pack Hunter",
    20: "Rare Seeker",
    25: "Holo Collector",
    30: "Elite Trader",
    35: "Master Collector",
    40: "Legendary Hunter",
    45: "Rainbow Chaser",
    50: "Ultimate Collector"
}

RARITY_TIERS = ["Common", "Uncommon", "Rare", "Legendary"]
# "Rainbow" Quality can only be obtained from NPC Trades
BORDER_TIERS = ["Non-Holo", "Foil", "Holo", "Rainbow"]
# "Perfect" Quality can only be obtained from NPC Trades
QUALITY_TIERS = ["Poor", "Good", "Excellent", "Perfect"]

RARITY_WORTH = {"Common": 1, "Uncommon": 3, "Rare": 20, "Legendary": 100}
BORDER_WORTH = {"Non-Holo": 1.5, "Foil": 2, "Holo": 3.5, "Rainbow": 8}
# "Perfect" Quality can only be obtained from NPC Trades
QUALITY_WORTH = {"Poor": 0.5, "Good": 1, "Excellent": 2.6, "Perfect": 4}

UPGRADE_COSTS = {
    1: {"items": {"Upgrade Card": 1, "Magical Powder": 2}, "coins": 10},
    2: {"items": {"Upgrade Card": 1, "Fiery Leather": 2}, "coins": 25},
    3: {"items": {"Upgrade Card": 2, "Void Crystal": 1, "Quantum Ball": 2}, "coins": 100}
}

SPECIAL_EVENTS = [
    {
        "name": "Coin Frenzy",
        "type": "bonus_coins",
        "description": "All coin rewards are doubled!",
        "multiplier": 2
    },
    {
        "name": "Rare Drop Festival",
        "type": "rare_items",
        "description": "Rare items drop more frequently from chests!",
        "bonus_items": {"Void Crystal": 1, "Upgrade Card": 1}
    },
    {
        "name": "Flash Sale",
        "type": "limited_shop",
        "description": "Special limited items available in the shop!",
        "limited_items": {
            "Mystery Box": {"cost": {"Magical Powder": 25, "Fiery Leather": 10, "Quantum Ball": 10}, "reward": {"Void Crystal": 1, "Celestial Wand": 1}},
            "Booster Bundle": {"cost": {"Fiery Leather": 10, "Magical Powder": 10}, "reward": {"Quantum Ball": 3, "Upgrade Card": 2}}
        }
    }
]

EVENT_DURATIONS = {
    "short": 1/24,    # 1 hour in days
    "medium": 1,      # 24 hours
    "long": 3         # 3 days
}


def get_title(level):
    title = "Novice Collector"
    for lvl, t in PLAYER_TITLES.items():
        if level >= lvl:
            title = t
    return title


class Card():
    def __init__(self, name, rarity, border, image_quality, worth):
        self.name = name
        self.rarity = rarity
        self.border = border
        self.image_quality = image_quality
        self.worth = worth

    def __str__(self):
        return f"{self.name} ({self.rarity}) - ${self.worth}"

    def to_dict(self):
        return {
            "name": self.name,
            "rarity": self.rarity,
            "border": self.border,
            "image_quality": self.image_quality,
            "worth": self.worth
        }


class Pack:
    def __init__(self):
        self.cards = []
        self.prob = {
            "Common": 0.6,
            "Uncommon": 0.25,
            "Rare": 0.1,
            "Legendary": 0.05
        }
        self.borders = ["Holo", "Non-Holo", "Foil"]
        self.image_qualities = ["Good", "Excellent", "Mint"]

    def generate_card(self):
        rarity = random.choices(list(self.prob.keys()),
                                weights=self.prob.values())[0]
        border = random.choice(self.borders)
        image_quality = random.choice(self.image_qualities)
        worth = self.calculate_worth(rarity, border, image_quality)
        # Changed names
        name = f"{rarity} {random.choice(CREATURE_CARDS)}"
        return Card(name, rarity, border, image_quality, worth)

    def calculate_worth(self, rarity, border, image_quality):
        worth = 0
        if rarity == "Common":
            worth = 1
        elif rarity == "Uncommon":
            worth = 5
        elif rarity == "Rare":
            worth = 20
        elif rarity == "Legendary":
            worth = 100
        if border == "Holo":
            worth *= 2
        elif border == "Foil":
            worth *= 1.5
        elif border == "Non-Holo":
            worth *= 1
        if image_quality == "Excellent":
            worth *= 1.5
        elif image_quality == "Good":
            worth *= 1.2
        elif image_quality == "Mint":
            worth *= 1.7
        return round(worth, 2)

    def open_pack(self):
        pack_value = 0
        cards = []
        for _ in range(5):
            card = self.generate_card()
            cards.append(card)
            pack_value += card.worth
        return cards, pack_value

    def verify(self, save_manager):
        open_filepath = "Database/openpackdata.json"
        exp_filepath = "Database/expdata.json"
        default_exp_data = {"level": 1, "exp": 0}
        default_coins_data = {"coins": 0}
        os.makedirs("Database", exist_ok=True)

        exp_data, status = save_manager.load(exp_filepath, default_exp_data)
        save_manager.handle_status(status, exp_filepath, default_exp_data)

        # For Lvl 10 checks, for pack quantity limiter
        level_req1 = exp_data["level"] >= 10
        # For Lvl 5 checks, for coins to buy packs for players past Lvl 5
        level_req2 = exp_data['level'] >= 5

        today = datetime.now().strftime("%Y-%m-%d")
        default_open_data = {"date": today, "opens_left": 10}

        # Coin Check (Level 5+ Players)
        if level_req2:
            coins_data, status = save_manager.load(
                "Database/coinsdata.json", default_coins_data)
            save_manager.handle_status(
                status, "Database/coinsdata.json", default_coins_data)

            pack_cost = 200

            if coins_data["coins"] < pack_cost:
                console.print(f"[yellow]You need {pack_cost} coins to open a pack! You have {coins_data["coins"]}")
                time.sleep(2)
                return False

            # Deduct coins
            coins_data["coins"] -= pack_cost
            save_manager.save("Database/coinsdata.json", coins_data)
            console.print(f"[bold green]-{pack_cost} coins! Remaining: {coins_data['coins']}[/]")

        # Pack Limiter (Level 10+)
        if not level_req1:
            time.sleep(2)
            return True  # ✅ under level 10, unlimited opens

        today = datetime.now().strftime("%Y-%m-$d")
        default_open_data = {"date": today, "opens_left": 10}

        open_data, status = save_manager.load(open_filepath, default_open_data)
        save_manager.handle_status(status, open_filepath, default_open_data)

        if open_data["date"] != today:
            open_data = {"date": today, "opens_left": 10}

        if open_data["opens_left"] <= 0:
            console.print("[bold yellow]You've reached your daily pack open limit![/] [dim]Come back tomorrow.[/]")
            return False

        # Deduct one open and save
        open_data["opens_left"] -= 1
        save_manager.save(open_filepath, open_data)

        console.print(f"[yellow]Pack opens remaining today: {open_data['opens_left']}/10[/]")
        return True


class ClassIcard:
    def __init__(self, Icard):
        self.Icard = Icard

    def __str__(self):
        return self.Icard

    def to_dict(self, quantity=1):
        return {
            "item_name": self.Icard,
            "quantity": quantity
        }


class ItemPack:
    def __init__(self):
        self.items = ["Astral Wand", "Fiery Leather",
                      "Quantum Ball", "Orbital Boots", "Magical Powder"]

<<<<<<< HEAD:Pokepy v2.3.0.py
    def verify(self, save_manager):
        open_filepath = "Database/openpackdata2.json"
        exp_filepath = "Database/expdata.json"
        default_exp_data = {"level": 1, "exp": 0}
        default_coins_data = {"coins": 0}
        os.makedirs("Database", exist_ok=True)

        exp_data, status = save_manager.load(exp_filepath, default_exp_data)
        save_manager.handle_status(status, exp_filepath, default_exp_data)

        # For Lvl 10 checks, for pack quantity limiter
        level_req1 = exp_data["level"] >= 10
        # For Lvl 5 checks, for coins to buy packs for players past Lvl 5
        level_req2 = exp_data['level'] >= 5

        today = datetime.now().strftime("%Y-%m-%d")
        default_open_data = {"date": today, "opens_left": 10}

        # Coin Check (Level 5+ Players)
        if level_req2:
            coins_data, status = save_manager.load(
                "Database/coinsdata.json", default_coins_data)
            save_manager.handle_status(
                status, "Database/coinsdata.json", default_coins_data)

            pack_cost = 150  # 150 for item packs, 200 for card packs.

            if coins_data["coins"] < pack_cost:
                console.print(f"[bold yellow]You need {pack_cost} coins to open a pack![/] [dim]You have:[/] [orange1]{coins_data["coins"]}[/]")
                time.sleep(2)
                return False

            # Deduct coins=p
            coins_data["coins"] -= pack_cost
            save_manager.save("Database/coinsdata.json", coins_data)
            console.print(f"[yellow]-{pack_cost} coins![/] [dim]Remaining:[/] [orange]{coins_data['coins']}[/]")
        # Pack Limiter (Level 10+)
        if not level_req1:
            time.sleep(2)
            return True  # under level 10, unlimited opens

        today = datetime.now().strftime("%Y-%m-$d")
        default_open_data = {"date": today, "opens_left": 10}

        open_data, status = save_manager.load(open_filepath, default_open_data)
        save_manager.handle_status(status, open_filepath, default_open_data)

        if open_data["date"] != today:
            open_data = {"date": today, "opens_left": 10}

        if open_data["opens_left"] <= 0:
            console.print("[bold yellow]You've reached your daily pack open limit! Come back tomorrow.[/]")
            return False

        # Deduct one open and save
        open_data["opens_left"] -= 1
        save_manager.save(open_filepath, open_data)

        console.print(
            f"[dim]Pack opens remaining today:[/] [orange1]{open_data['opens_left']}/10[/]")
        return True

=======
>>>>>>> f5f1296e22b772fc9dbc51e2b21925db8ea5fbeb:Pokepy v2.2.0.1.py
    def generate_Icard(self):
        item = random.choices(list(self.items))[0]
        return ClassIcard(item)

    def open_Ipack(self):
        cards = []
        for _ in range(5):
            card = self.generate_Icard()
            cards.append(card)
        return cards


class Player:
    def __init__(self, save_manager):
        self.save_manager = save_manager
        self.level = 1
        self.exp = 0

    def add_cards(self, cards, save_manager):
        os.makedirs("Database", exist_ok=True)
        filepath = "Database/carddata.json"

        default = []

        existing_data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        for card in cards:
            existing_data.append(card.to_dict())

        save_manager.save(filepath, existing_data)

    def auto_addItems(self, item_counts, save_manager):
        os.makedirs("Database", exist_ok=True)
        filepath = "Database/itemdata.json"

        # Initialize first to avoid UnboundLocalError
        default = []

        # Then try to read existing data
        existing_data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        # Modify
        for name, qty in item_counts.items():
            for existing_item in existing_data:
                if existing_item["item_name"] == name:
                    existing_item["quantity"] += qty
                    break
            else:
                existing_data.append(ClassIcard(name).to_dict(qty))

        # Write
        save_manager.save(filepath, existing_data)

    def view_collection(self, save_manager):
        filepath = "Database/carddata.json"
        default = []

        cards, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        if not cards:
            print("Collection is empty.")
            time.sleep(2)
            return

        print("\n=== YOUR CARD COLLECTION ===")
        for i, card in enumerate(cards, start=1):
            print(f"{i}. {card['name']}")
            print(f"   Rarity       : {card['rarity']}")
            print(f"   Border       : {card['border']}")
            print(f"   Image Quality: {card['image_quality']}")
            print(f"   Worth        : ${card['worth']:.2f}")
            print()
        print(f"Total cards: {len(cards)}")
        print("============================\n")

    def view_items(self, save_manager):
        filepath = "Database/itemdata.json"
        default = []

        items, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        print("\n=== YOUR ITEM INVENTORY ===")
        for i, item in enumerate(items, start=1):
            print(f"{i}. {item['item_name']} x{item['quantity']}")
        print("===========================\n")

    def gain_exp(self, amount, save_manager):
        if self.level >= 50:
            console.print("[cyan1]You're at max level![/]")
            return
        self.exp += amount
        console.print(f"[green1]You gained:[/] [blue1]{amount} EXP![/]")
        self.check_level_up()
        self.save_progress(save_manager)

    def check_level_up(self, sound_manager=None):
        while self.level < 50:
            level_up_exp = int(100 * (self.level ** 1.5))
            if self.exp >= level_up_exp:
                self.exp -= level_up_exp
                self.level += 1
                console.print(
                    f"[green1]You just leveled up to[/] [purple]Level {self.level}![/]")
                if sound_manager:
                    sound_manager.play_sfx("level_up.mp3")
            else:
                break

    def save_progress(self, save_manager):
        os.makedirs("Database", exist_ok=True)
        data = {"level": self.level, "exp": self.exp}
        save_manager.save("Database/expdata.json", data)

    def load_progress(self, save_manager):
        filepath = "Database/expdata.json"
        default = {"level": 1, "exp": 0}

        data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        self.level = data.get("level", 1)
        self.exp = data.get("exp", 0)

    def add_coins(self, amount, save_manager, event=None):
        if event:
            from __main__ import SpecialEvents
            amount = SpecialEvents().apply_bonus_coins(amount, event)

        os.makedirs("Database", exist_ok=True)
        FILEPATH = "Database/coinsdata.json"
        default = {"coins": 0}

        # Load with hash check
        existing_data, status = save_manager.load(FILEPATH, default)
        save_manager.handle_status(status, FILEPATH, default)

        existing_data["coins"] += amount

        save_manager.save(FILEPATH, existing_data)

        console.print(
            f"[bold yellow]+{amount} coins added![/] [dim]Total:[/] [yellow]{existing_data['coins']} coins.[/]")

    def spend_money(self, amount, save_manager):
        filepath = "Database/coinsdata.json"
        default = {"coins": 0}

        existing_data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        # Check if enough coins
        if amount > existing_data["coins"]:
            console.print(
                f"[bold yellow]Not enough coins![/] [dim]You have[/] [pink1]1000 coins.[/]")
            return False

        # Deduct coins
        existing_data["coins"] -= amount

        # Save with hash
        save_manager.save(filepath, existing_data)

        console.print("[bold red]-100[/] coins spent! [dim]Remaining:[/] [orange1]1000 coins[/]")
        return True

    def show_stats(self, save_manager):
        os.makedirs("Database", exist_ok=True)
        FILEPATH1 = "Database/coinsdata.json"
        default = {"coins": 0}  # default if file doesn't exist yet

        coins_data, status = save_manager.load(FILEPATH1, default)
        save_manager.handle_status(status, FILEPATH1, default)

        next_level_exp = int(100 * (self.level ** 1.5)
                             ) if self.level < 50 else 0

        print("\n=== PLAYER STATS ===")
        print(f"Level    : {self.level}{' (MAX)' if self.level == 50 else ''}")
        print(
            f"EXP      : {self.exp} / {next_level_exp if self.level < 50 else 'MAX'}")
        print(f"Coins    : {coins_data["coins"]}")
        print("====================\n")

    def upgrade_card(self, p_coins, save_manager):
        filepath = "Database/carddata.json"
        exp_filepath = "Database/expdata.json"
        default_cards = []
        default_level = {"level": 1, "exp": 0}
        level_req = False
        upd_type = 0  # 0 = Basic | 1 = Advanced

        cards, status1 = save_manager.load(filepath, default_cards)
        save_manager.handle_status(status1, filepath, default_cards)

        exp_data, status2 = save_manager.load(exp_filepath, default_level)
        save_manager.handle_status(status2, exp_filepath, default_level)
        exp = exp_data["level"]

        if exp >= 10:
            level_req = True

        print("=== SELECT UPGRADE TYPE ===\n"
              "1. Basic Upgrade\n"
              "2. Advanced Upgrade\n"
              )

        inp = input("Select an Upgrade Type: ").strip()

        if inp not in ("1", "2"):
            print(
                "Please enter a valid number and don't leave the space blank. Try again.")
            time.sleep(2)
            return

        if inp == "2" and level_req:
            upd_type = 1
            print("Currently in Advanced mode.\n")
            time.sleep(2)
        elif inp == "2" and level_req is False:
            print(
                f"You are currently not eligible for this Upgrade Type. Your current level is {exp}. Only Lvl 10 and above are allowed.\n")
            input("Press ENTER to continue...")
            return
        elif inp == "1":
            print("Currently in Basic mode\n")
            time.sleep(2)

        # Show collection
        print("\n=== SELECT A CARD TO UPGRADE ===")
        for i, card in enumerate(cards, start=1):
            print(
                f"{i}. {card['name']} | Rarity: {card['rarity']} | Border: {card['border']} | Quality: {card['image_quality']} | Worth: ${card['worth']:.2f}")
        print()

        # Select card
        try:
            choice = int(input("Select a card number (0 to cancel): "))
            if choice == 0:
                return
            if choice < 1 or choice > len(cards):
                print("Invalid choice.")
                return
        except ValueError:
            print("Please enter a valid number.")
            return

        selected_card = cards[choice - 1]
        print(f"\nSelected: {selected_card['name']}")
        print(
            f"Rarity: {selected_card['rarity']} | Border: {selected_card['border']} | Quality: {selected_card['image_quality']}")

        if (selected_card["rarity"] == RARITY_TIERS[-1] and
            selected_card["border"] == BORDER_TIERS[-1] and
                selected_card["image_quality"] == QUALITY_TIERS[-1]):
            console.print("[purple]This card is fully maxed out![/] ([orange1]Legendary[/] | [red]Ra[/][yellow]in[/][blue1]bo[/][purple]w[/] | [green]Perfect[/])")
            return

        # Select upgrade type
        print("\nWhat would you like to upgrade?")
        print("1. Rarity")
        print("2. Border")
        print("3. Image Quality")
        upgrade_choice = input("Select upgrade type (0 to cancel): ").strip()

        if upgrade_choice == "0":
            time.sleep(2)
            return

        upgrade_map = {
            "1": ("rarity", RARITY_TIERS),
            "2": ("border", BORDER_TIERS),
            "3": ("image_quality", QUALITY_TIERS)
        }

        if upgrade_choice not in upgrade_map:
            console.print("[bold red]Invalid choice.[/]")
            time.sleep(2)
            return

        card_key, tiers = upgrade_map[upgrade_choice]
        current_value = selected_card[card_key]

        # Check if already max tier
        if current_value == tiers[-1]:
            console.print(f"[orange1]{card_key.capitalize()} is already at max tier ({tiers[-1]})![/]")
            return

        # Get next tier and cost
        current_index = tiers.index(current_value)
        next_tier = tiers[current_index + 1]
        cost = UPGRADE_COSTS[current_index + 1]
        cost_items = cost["items"]
        cost_coins = cost["coins"]

        # Show upgrade preview
        cost_str = ", ".join(f"{qty} {item}" for item,
                             qty in cost_items.items())
        console.print(f"\nUpgrade: {current_value} → [green1]{next_tier}[/]")
        print(f"Cost: {cost_str} + {cost_coins} coins")
        confirm = input("Confirm upgrade? (y/n): ").strip().lower()

        if confirm != "y":
            print("Upgrade cancelled.")
            time.sleep(2)
            return

        if next_tier in ("Rainbow", "Perfect") and level_req is False:
            print(
                f"You are not eligible for this upgrade. Your current level is {exp}. Requirement is Level 10 and above.")
            time.sleep(2)
            return
        elif next_tier in ("Rainbow", "Perfect") and upd_type == 0:
            print(
                "You are currently in basic upgrading mode. Switch to Advanced and try again.")
            time.sleep(2)
            return

        # Check coins
        if p_coins < cost_coins:
            console.print("Not enough coins! You have [yellow]1000[/] but need [orange1]2000[/]", style="#FF6B35")
            time.sleep(2)
            return

        # Check items
        item_filepath = "Database/itemdata.json"
        default_items = []

        existing_items, status3 = save_manager.load(
            item_filepath, default_items)
        save_manager.handle_status(status3, item_filepath, default_items)

        for required_item, required_qty in cost_items.items():
            for owned_item in existing_items:
                if owned_item["item_name"] == required_item:
                    if owned_item["quantity"] < required_qty:
                        console.print(f"Not enough {required_item}! You have [green1]{owned_item['quantity']}[/] but need [orange1]{required_qty}.[/]", style="#FF6B35")
                        time.sleep(2)
                        return
                    time.sleep(1)
                    break
            else:
                console.print(f"You do not have {required_item}", style="#FF6B35")
                time.sleep(2)
                return

        # Deduct coins
        self.spend_money(cost_coins, self.save_manager)

        # Deduct items
        for item_name, qty in cost_items.items():
            for owned_item in existing_items:
                if owned_item["item_name"] == item_name:
                    owned_item["quantity"] -= qty
                    break
        existing_items = [
            item for item in existing_items if item["quantity"] > 0]
        save_manager.save(item_filepath, existing_items)

        # Apply upgrade
        selected_card[card_key] = next_tier

        # Recalculate worth
        new_worth = (
            RARITY_WORTH[selected_card["rarity"]] *
            BORDER_WORTH[selected_card["border"]] *
            QUALITY_WORTH[selected_card["image_quality"]]
        )
        selected_card["worth"] = round(new_worth, 2)

        # Save updated cards
        save_manager.save(filepath, cards)

        console.print("\n[green]Upgrade successful![/]")
        print(f"{selected_card['name']} | Rarity: {selected_card['rarity']} | Border: {selected_card['border']} | Quality: {selected_card['image_quality']} | Worth: ${selected_card['worth']:.2f}")
        time.sleep(2)
        input("Press ENTER to continue...")

    def claim_daily(self, Cpack, save_manager):
        filepath = "Database/dailydata.json"
        today = datetime.now().strftime("%Y-%m-%d")

        # Load existing data
        default = {"last_claimed": None}
        existing_data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        # Check if already claimed today
        if existing_data["last_claimed"] == today:
            console.print(
                "You've already claimed your daily reward today!", style="#D37000")
            console.print("Come back tomorrow for [green]another reward![/]", style="#D11B9A")
            time.sleep(2)
            input("Press ENTER to continue...")

        console.print("==DAILY REWARD==",style="#FDD90C")
        print("Opening your daily reward...")
        time.sleep(1.5)

        # Randomly pick a reward tier
        reward_tiers = [
            {
                "name": "Small",
                "coins": random.randint(10, 30),
                "exp": random.randint(10, 30),
                "items": {random.choice(["Magical Powder", "Fiery Leather"]): random.randint(1, 3)},
                "cards": 0
            },
            {
                "name": "Medium",
                "coins": random.randint(30, 70),
                "exp": random.randint(30, 60),
                "items": {random.choice(["Quantum Ball", "Astral Wand"]): random.randint(1, 2)},
                "cards": 1
            },
            {
                "name": "Large",
                "coins": random.randint(70, 150),
                "exp": random.randint(60, 100),
                "items": {
                    random.choice(["Void Crystal", "Obisdian Shard"]): 1,
                    random.choice(["Magical Powder", "Quantum Ball"]): random.randint(2, 5)
                },
                "cards": 2
            }
        ]

        # Weighted random tier selection
        tier = random.choices(
            reward_tiers,
            weights=[50, 35, 15],  # Small=50%, Medium=35%, Large=15%
            k=1
        )[0]

        console.print(f"[green]You got a[/] [purple]{tier['name']} reward![/]\n")

        # Give coins
        self.add_coins(tier["coins"], save_manager)

        # Give EXP
        self.gain_exp(tier["exp"], save_manager)

        # Give items
        self.auto_addItems(tier["items"], self.save_manager)
        for item_name, qty in tier["items"].items():
            console.print(f"[green]+{qty} {item_name}[/]")

        # Give card packs
        if tier["cards"] > 0:
            console.print(f"Opening {tier['cards']} card pack(s)...",style="#69308A")
            for _ in range(tier["cards"]):
                time.sleep(1)
                cards, x = Cpack.open_pack()
                self.add_cards(cards, save_manager)
                for card in cards:
                    console.print(f"[green]+{card.name} ({card.rarity})[/]")

        # Save claimed date
        existing_data["last_claimed"] = today
        save_manager.save(filepath, existing_data)

        console.print(f"\n[bold green1]=== REWARD CLAIMED! ===[/]")
        print("Come back tomorrow for another reward!")
        time.sleep(2)
        input("Press ENTER to continue...")

    def show_about(self):
        print("\n=== ABOUT POKEPY ===")
        print("Game        : PokePy")
        print("Version     : v2.3.0")
        print("Developer   : JL (PyDevelopments)")
        print("Description : A terminal-based card game.")
        print()
        print("=== VERSION HISTORY ===")
        print("v2.0.0-alpha: Card upgrade system, daily rewards")
        print("v2.0.0-beta : Special events, bug fixes, exe packaging")
        print("v2.0.0      : Stable release")
        print("v2.1.0      : Sounds, Stats, Upgrades, Limits, Mass Inputs")
        print(
            "v2.2.0        : Anti-cheat, Account, Credits, New Limits, Optimized Saving Info")
        console.print("[green1]v2.3.0      : Item Limiter, Mass Sell, Display settings[/]")
        print("====================\n")
        time.sleep(2)
        console.print("\n=== CREDITS ===", style="#07C9B9")
        console.print("BGM -> oceanking (Pixabay)", style="#EBDA42")
        console.print("Card Sounds -> freesound_community (Pixabay)", style="#BB1182")
        console.print("Level Up Sound -> Sunovia (Pixabay)", style="#5111B8")
        console.print("Menu Nav. Sound -> SoundReality (Pixabay)", style="#5ACA0F")
        console.print("[#DD49B8]===============================[/]")
        console.print("[#E2860D]For any concerns/inquiries regarding credits, please email here: lugasan.pydevelopments@gmail.com[/]")
        console.print("[#DD49B8]===============================[/]")
    def trade_sell_cards(self, save_manager):  # Updated this function for PokePy v2.3
        filepath = "Database/carddata.json"
        default_cards = []
        trade_filepath = "Database/tradedata.json"
        today = datetime.now().strftime("%Y-%m-%d")
        default_trade = {"date": today, "trades_left": 3}
        cards, status1 = save_manager.load(filepath, default_cards)
        save_manager.handle_status(status1, filepath, default_cards)
        if not cards:
            print("Your card collection is empty")
            time.sleep(2)
            return
        # Load trade data
        trade_data, status2 = save_manager.load(trade_filepath, default_trade)
        save_manager.handle_status(status2, trade_filepath, default_trade)
        # Reset if it's a new day
        if trade_data["date"] != today:
            trade_data = {"date": today, "trades_left": 3}
        print("\n=== CARD TRADING & SELLING === (NEW FEATURE! SELL YOUR WHOLE COLLECTION!)")
        print("1. Sell card/s for coins")
        print(
            f"2. Trade a card with BOT ({trade_data['trades_left']}/3 trades left today)")
        opt = input("Choose an option (0 to cancel): ").strip()
        if opt == "0":
            time.sleep(2)
            return
        # Show collection
        print("\nYour Card Collection:")
        for i, card in enumerate(cards, start=1):
            print(
                f"{i}. {card['name']} | Rarity: {card['rarity']} | Border: {card['border']} | Quality: {card['image_quality']} | Worth: ${card['worth']:.2f}")
        print()
        if opt == "1":
            print("Enter card number/s to sell separated by commas (e.g. 1,3,5 ): ")
            raw = input(
                "Select cards (0 to cancel, 'all' to sell all cards): ").lower().strip()
            if raw == "0":
                print("Canceled")
                time.sleep(2)
                return
            elif raw == "all":
                inp = input(
                    "In this option, all of the cards in your collection will be sold! Are you sure? (y/n): ").lower().strip()
                if inp == "y":
                    try:
                        total_sell_all_price = round(
                            sum(card["worth"] * 0.80 for card in cards))
                        print("Total card costs: ", total_sell_all_price)
                        time.sleep(1.5)
                        self.add_coins(int(total_sell_all_price), save_manager)
                        time.sleep(2)
                        print("Cleaning up your collection...")
                        save_manager.delete_save(filepath)
                        time.sleep(2)
                        print("Successfully sold all cards")
                        time.sleep(1)
                    except (ValueError, Exception) as err:
                        print("Error in processing your request:", err)
                        time.sleep(2)
                        main()
            # Parse input
            try:
                choices = [int(x.strip()) for x in raw.split(",")]
            except ValueError:
                print("Invalid Input. Use numbers separated by commas")
                time.sleep(2)
                return
            # Validate Choices
            invalid = [c for c in choices if c < 1 or c > len(cards)]
            if invalid:
                print(f"Invalid card numbers: {invalid}")
                time.sleep(2)
                return
            # Remove Duplicates
            choice = list(set(choices))
            # Show selected cards and total sell price
            selected_cards = [cards[c - 1] for c in choices]
            total_sell = round(
                sum(card["worth"] * 0.75 for card in selected_cards), 2)
            print(f"\nSelected Cards:")
            for card in selected_cards:
                sell_price = round(card["worth"] * 0.75, 2)
                print(f" - {card['name']} -> ${sell_price}")
            print(f"Total sell price: ${total_sell}")
            conf = input("Confirm sell? (y/n): ").strip().lower()
            if conf != "y":
                print("Sell cancelled.")
                time.sleep(2)
                return
            # Remove sold cards (remove in reverse order to avoid index shifting)
            for i in sorted([c - 1 for c in choices], reverse=True):
                cards.pop(i)
            save_manager.save(filepath, cards)
            self.add_coins(int(total_sell), save_manager)
            console.print(
                f"[green]Successfully sold {len(choices)} card(s) for ${total_sell}![/]")
        elif opt == "2":
            # Check trades left
            if trade_data["trades_left"] <= 0:
                console.print(
                    f"[bold red]No trades left today! Come back tomorrow.[/]")
                time.sleep(2)
                return
            # Select card to trade away
            try:
                choice = int(
                    input("Select a card to trade away (0 to cancel): "))
                if choice == 0:
                    time.sleep(2)
                    return
                if choice < 1 or choice > len(cards):
                    print("Invalid choice.")
                    time.sleep(2)
                    return
            except ValueError:
                print("Please enter a valid number.")
                time.sleep(2)
                return
            your_card = cards[choice - 1]
            # Generate random Bot card
            npc_rarities = {
                "Common": ["Common Balbuzer", "Common Spookie", "Common Fireguard"],
                "Uncommon": ["Uncommon Dreamy", "Uncommon Jiggleboo", "Uncommon Peckoo"],
                "Rare": ["Rare Pykagloo", "Rare Grengie", "Rare Mewmew"],
                "Legendary": ["Legendary Fireguard", "Legendary Dragoneer"]
                # Mewmew, Dreamy, Grengie, Peckoo, and Dragoneer creature cards
                # should only be created here, for an NPC trade card.
            }
            npc_borders = ["Non-Holo", "Foil", "Holo", "Rainbow"]
            npc_qualities = ["Poor", "Good", "Excellent", "Perfect"]
            npc_rarity = random.choice(list(npc_rarities.keys()))
            npc_name = random.choice(npc_rarities[npc_rarity])
            npc_border = random.choice(npc_borders)
            npc_quality = random.choice(npc_qualities)
            npc_worth = round(
                RARITY_WORTH[npc_rarity] *
                BORDER_WORTH[npc_border] *
                QUALITY_WORTH[npc_quality], 2
            )
            npc_card = {
                "name": npc_name,
                "rarity": npc_rarity,
                "border": npc_border,
                "image_quality": npc_quality,
                "worth": npc_worth
            }
            print(
                f"\nYou are trading: {your_card['name']} (Worth: ${your_card['worth']:.2f})")
            print(f"\nNPC offers: {npc_card['name']}")
            print(f"  Rarity  : {npc_card['rarity']}")
            print(f"  Border  : {npc_card['border']}")
            print(f"  Quality : {npc_card['image_quality']}")
            print(f"  Worth   : ${npc_card['worth']:.2f}")
            if npc_worth < your_card["worth"]:
                console.print(
                    f"[orange1]Warning! Bot's card is worth less than yours![/]")
            confirm = input("\nAccept trade? (y/n): ").strip().lower()
            if confirm != "y":
                print("Trade cancelled.")
                return
            # Swap cards
            cards[choice - 1] = npc_card
            save_manager.save(filepath, cards)
            # Update trades left
            trade_data["trades_left"] -= 1
            save_manager.save(trade_filepath, trade_data)
            console.print(
                f"[bold green]Successfully traded {your_card['name']} for {npc_card['name']}![/]")
            console.print( # should be colored as warning
                f"{trade_data['trades_left']}/3 trades remaining today.", style="#FF6B35")
        else:
            console.print("[bold red]Invalid option.[/]")

    def show_card_stats(self, save_manager):
        filepath = "Database/carddata.json"
        default = []

        cards, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        if not cards:
            print("Your card collection is empty.")
            time.sleep(2)
            return

        # Count breakdowns
        rarity_count = {}
        border_count = {}
        quality_count = {}
        total_worth = 0
        most_valuable = cards[0]
        rarest_card = cards[0]
        rarity_order = ["Common", "Uncommon", "Rare", "Legendary"]

        for card in cards:
            r = card["rarity"]
            rarity_count[r] = rarity_count.get(r, 0) + 1

            b = card["border"]
            border_count[b] = border_count.get(b, 0) + 1

            q = card["image_quality"]
            quality_count[q] = quality_count.get(q, 0) + 1

            total_worth += card["worth"]

            if card["worth"] > most_valuable["worth"]:
                most_valuable = card

            if rarity_order.index(card["rarity"]) > rarity_order.index(rarest_card["rarity"]):
                rarest_card = card

        # Print terminal stats
        print("\n=== CARD COLLECTION STATISTICS ===")
        print(f"Total Cards      : {len(cards)}")
        print(f"Total Worth      : ${total_worth:.2f}")
        print(
            f"\nMost Valuable    : {most_valuable['name']} (${most_valuable['worth']:.2f})")
        print(
            f"Rarest Card      : {rarest_card['name']} ({rarest_card['rarity']})")

        print(f"\n--- Rarity Breakdown ---")
        for rarity in rarity_order:
            count = rarity_count.get(rarity, 0)
            pct = (count / len(cards)) * 100
            bar = "█" * int(pct / 5)
            print(f"{rarity:<12}: {bar:<20} {count} ({pct:.1f}%)")

        print(f"\n--- Border Breakdown ---")
        border_order = ["Non-Holo", "Foil", "Holo", "Rainbow"]
        for border in border_order:
            count = border_count.get(border, 0)
            pct = (count / len(cards)) * 100
            bar = "█" * int(pct / 5)
            print(f"{border:<12}: {bar:<20} {count} ({pct:.1f}%)")

        print(f"\n--- Quality Breakdown ---")
        quality_order = ["Poor", "Good", "Excellent", "Perfect"]
        for quality in quality_order:
            count = quality_count.get(quality, 0)
            pct = (count / len(cards)) * 100
            bar = "█" * int(pct / 5)
            print(f"{quality:<12}: {bar:<20} {count} ({pct:.1f}%)")

        print("===================================\n")

        # Ask to show graph
        show_graph = input("Show visual graph? (y/n): ").strip().lower()
        if show_graph != "y":
            print("Returning...")
            time.sleep(2)
            return

        # Generate graph
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        fig.suptitle("Card Collection Statistics",
                     fontsize=16, fontweight="bold")

        # Rarity pie chart
        rarity_labels = [k for k in rarity_order if k in rarity_count]
        rarity_values = [rarity_count[k] for k in rarity_labels]
        rarity_colors = ["#a8d8a8", "#7ec8e3", "#c8a8e8", "#f4c875"]
        axes[0].pie(rarity_values, labels=rarity_labels,
                    colors=rarity_colors, autopct="%1.1f%%", startangle=90)
        axes[0].set_title("Rarity Breakdown")

        # Border bar chart
        border_labels = [b for b in border_order if b in border_count]
        border_values = [border_count[b] for b in border_labels]
        border_colors = ["#d3d3d3", "#c8e6c9", "#b3d9f5", "#f4c875"]
        axes[1].bar(border_labels, border_values,
                    color=border_colors[:len(border_labels)])
        axes[1].set_title("Border Breakdown")
        axes[1].set_ylabel("Count")

        # Quality bar chart
        quality_labels = [q for q in quality_order if q in quality_count]
        quality_values = [quality_count[q] for q in quality_labels]
        quality_colors = ["#ef9a9a", "#ffcc80", "#a5d6a7", "#80cbc4"]
        axes[2].bar(quality_labels, quality_values,
                    color=quality_colors[:len(quality_labels)])
        axes[2].set_title("Quality Breakdown")
        axes[2].set_ylabel("Count")

        plt.tight_layout()
        plt.savefig("Database/card_stats.png", dpi=150, bbox_inches="tight")
        plt.close()
        console.print(f"[bold green]Graph saved! Opening...[/]")

        # Open the image automatically
        import subprocess
        subprocess.Popen(["start", "Database/card_stats.png"], shell=True)


class Shop:
    def __init__(self):
        self.stocklist = ["ON STOCK", "NO STOCK"]
        self.randchoice = random.choice(self.stocklist)

    def verify(self, buy, inv, save_manager):
        # buy = the item the player wants to buy (string)
        # inv = dict of items the player needs to spend e.g. {"Astral Wand": 2}

        filepath = "Database/itemdata.json"
        default = []

        existing_data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        # Check if player has enough of each required item
        for required_item, required_qty in inv.items():
            for owned_item in existing_data:
                if owned_item["item_name"] == required_item:
                    if owned_item["quantity"] < required_qty:
                        console.print(
                            f"[#FF6B35]Not enough {required_item}! You have {owned_item['quantity']} but need[/] [red]{required_qty}[/].")
                        time.sleep(2)
                        return False
                    break
            else:
                # Item not found in inventory at all
                console.print(f"You don't have any {required_item}!", style="#FF6B35")
                time.sleep(2)
                return False

        console.print(f"Purchase verified! You can buy {buy}.[/]")
        time.sleep(2)
        return True

    def cts(self, p, events, active_event, save_manager):
        print("Welcome to the Shop, player!\n")
        print("CURRENT STOCKS")
        print(f"1. Obsidian Shard     - 20 Magical Powder, 10 Fiery Leather, and 2 Void Crystal")
        print(f"2. Upgrade Card       - 1 Quantum Ball, 10 Magical Powder")
        print(f"3. Chest              - 3 Magical Powder, 5 Fiery Leather")
        print(f"4. Celestial Wand     - {self.randchoice}")
        print()

        if self.randchoice == "ON STOCK":
            print(
                f"Celestial Wand costs: 5 Fiery Leather, 5 Magical Powder, 4 Quantum Ball, 1 Astral Wand and 1 Obsidian Shard.\n")

        # Show limited items if Flash Sale is active
        limited = events.get_limited_shop_items(active_event)
        if limited:
            console.print("[cyan]=== FLASH SALE - LIMITED ITEMS ===[/]")
            for i, (item_name, details) in enumerate(limited.items(), start=5):
                cost_str = ", ".join(f"{qty} {item}" for item,
                                     qty in details["cost"].items())
                print(f"{i}. {item_name} - {cost_str}")
            print()

        # Define shop items
        shop_items = {
            "1": {"name": "Obsidian Shard", "cost": {"Magical Powder": 20, "Fiery Leather": 10, "Void Crystal": 2}},
            "2": {"name": "Upgrade Card", "cost": {"Quantum Ball": 1, "Magical Powder": 10}},
            "3": {"name": "Chest", "cost": {"Magical Powder": 3, "Fiery Leather": 5}},
            "4": {"name": "Celestial Wand", "cost": {"Fiery Leather": 5, "Magical Powder": 5, "Quantum Ball": 4, "Obsidian Shard": 1, "Astral Wand": 1}}
        }

        inp = input("Please select an item to trade: ")

        # Handle limited shop items
        if limited:
            limited_keys = {str(i): name for i, name in enumerate(
                limited.keys(), start=5)}
            if inp in limited_keys:
                limited_name = limited_keys[inp]
                limited_details = limited[limited_name]

                cost_str = ", ".join(f"{qty} {item}" for item,
                                     qty in limited_details["cost"].items())
                print(f"\nYou selected: {limited_name}")
                print(f"Cost: {cost_str}")

                try:
                    qty = int(
                        input("How many do you want to buy? (1-10): ").strip())
                    if qty < 1 or qty > 10:
                        print("Invalid Quantity.")
                        time.sleep(2)
                        return
                except ValueError:
                    print("Invalid quantity.")
                    time.sleep(2)
                    return

                total_cost = {item: amount * qty for item,
                              amount in limited_details["cost"].items()}
                total_cost_str = ", ".join(
                    f"{amount} {item}" for item, amount in total_cost.items())
                print(f"Total cost for {qty}x: {total_cost_str}")
                confirm = input("Confirm buy? (y/n): ").strip().lower()

                if confirm != "y":
                    print("Trade cancelled.")
                    time.sleep(2)
                    return

                if not self.verify(limited_name, total_cost):
                    time.sleep(2)
                    return

                self.deduct_items(total_cost)
                for _ in range(qty):
                    p.auto_addItems(limited_details["reward"])
                    console.print(f"[green]You successfully bought {qty}x {limited_name}![/]")
                time.sleep(3)
                return

        # Handle regular shop items
        if inp not in shop_items:
            print("Item not found. Try again!")
            time.sleep(2)
            return

        if inp == "4" and self.randchoice == "NO STOCK":
            console.print(
                f"[#AC008F]Celes[/][#FFF45E]tial[/] [#E61C1C]Wand[/] is [#FF6B35]NOT on stock.[/] Try again later!")
            time.sleep(2)
            return

        selected = shop_items[inp]
        name = selected["name"]
        cost = selected["cost"]

        # Ask quantity
        try:
            qty = int(input(f"How many {name} do you want? (1-10): ").strip())
            if qty < 1 or qty > 10:
                print("Invalid quantity.")
                time.sleep(2)
                return
        except ValueError:
            print("Invalid quantity.")
            time.sleep(2)
            return

        # Multiply cost by quantity
        total_cost = {item: amount * qty for item, amount in cost.items()}
        cost_str = ", ".join(f"{amount} {item}" for item,
                             amount in total_cost.items())
        print(f"\nYou Selected: {qty}x {name}")
        print(f"Total cost: {cost_str}")
        confirm = input("Confirm buy? (y/n): ").strip().lower()

        if confirm != "y":
            print("Trade cancelled.")
            time.sleep(2)
            return

        if not self.verify(name, cost, save_manager):
            time.sleep(2)
            return

        if inp == "3":
            self.deduct_items(total_cost, save_manager)
            for _ in range(qty):
                self.open_chest(p, active_event)
                time.sleep(1)
                return

        self.deduct_items(total_cost, save_manager)
        for _ in range(qty):
            p.auto_addItems({name: 1}, save_manager)
            console.print(f"[bold green]You successfully bought {qty}x {name}![/]")

    def deduct_items(self, cost, save_manager):
        filepath = "Database/itemdata.json"
        default = []

        existing_data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        for item_name, qty in cost.items():
            for owned_item in existing_data:
                if owned_item["item_name"] == item_name:
                    owned_item["quantity"] -= qty
                    break

        # Remove items with 0 or less quantity
        existing_data = [
            item for item in existing_data if item["quantity"] > 0]

        save_manager.save(filepath, existing_data)

    def open_chest(self, p, event=None):
        console.print(f"\nOpening chest...", style="#12C43E")
        time.sleep(1.5)

        # Loot pool with weights — lower weight = rarer
        loot_pool = [
            {"name": "Magical Powder", "weight": 40},
            {"name": "Fiery Leather", "weight": 30},
            {"name": "Quantum Ball", "weight": 20},
            {"name": "Void Crystal", "weight": 7},  # rare exclusive
        ]

        names = [item["name"] for item in loot_pool]
        weights = [item["weight"] for item in loot_pool]

        # Random amount of random items (1-5)
        num_items = random.randint(1, 5)
        loot = random.choices(names, weights=weights, k=num_items)

        # Count duplicates
        loot_counts = {}
        for item in loot:
            loot_counts[item] = loot_counts.get(item, 0) + 1

        if event:
            loot_counts = SpecialEvents().apply_rare_drops(loot_counts, event)

        # Display loot
        console.print("[dim]You got:[/]")
        for item_name, qty in loot_counts.items():
            if item_name == "Void Crystal":
                console.print(f"[#5301A0]  - {item_name} x{qty} (RARE!)[/]")
            else:
                print(f"  - {item_name} x{qty}")

        time.sleep(1)

        p.auto_addItems(loot_counts)
        console.print(f"[bold green] Items added to your inventory![/]")


class SpecialEvents:
    def __init__(self):
        self.filepath = "Database/eventdata.json"
        os.makedirs("Database", exist_ok=True)

    def _load_event(self):
        if not os.path.exists(self.filepath):
            return None
        with open(self.filepath, "r") as f:
            content = f.read()
            if content.strip():
                return json.loads(content)
        return None

    def _save_event(self, event_data):
        with open(self.filepath, "w") as f:
            json.dump(event_data, f, indent=4)

    def check_event(self):
        existing = self._load_event()
        now = datetime.now()

        # Check if current event is still active
        if existing and existing.get("active"):
            end_time = datetime.strptime(
                existing["end_time"], "%Y-%m-%d %H:%M:%S")
            if now < end_time:
                return existing  # event still running
            else:
                # Event expired
                console.print(
                    f"[#FF6B35]The {existing['name']} event has ended![/]")
                existing["active"] = False
                self._save_event(existing)

        # Random chance to trigger a new event (30% chance per day)
        if random.random() < 0.99:
            return self.start_event()

        return None

    def start_event(self):
        # Pick random event and duration
        event = random.choice(SPECIAL_EVENTS)
        duration_key = random.choice(["short", "medium", "long"])
        duration_days = EVENT_DURATIONS[duration_key]

        now = datetime.now()
        end_time = now + timedelta(days=duration_days)

        duration_display = {
            "short": "1 hour",
            "medium": "24 hours",
            "long": "3 days"
        }

        event_data = {
            "name": event["name"],
            "type": event["type"],
            "description": event["description"],
            "duration": duration_display[duration_key],
            "start_time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            "active": True,
            "data": event
        }

        self._save_event(event_data)

        console.print("\n[#6CE2FF]=== SPECIAL EVENT STARTED ===[/]")
        console.print(f"[#DA239D]{event['name']}[/]")
        print(f"{event['description']}")
        print(f"Duration: {duration_display[duration_key]}")
        console.print("[#6CE2FF]=============================[/]\n")
        time.sleep(2)

        return event_data

    def show_active_event(self):
        existing = self._load_event()
        if not existing or not existing.get("active"):
            console.print("[#FF6B35]No special event is currently active.[/]")
            return

        now = datetime.now()
        end_time = datetime.strptime(existing["end_time"], "%Y-%m-%d %H:%M:%S")

        if now >= end_time:
            console.print("[#FFA703]No special event is currently active.[/]")
            return

        remaining = end_time - now
        hours = int(remaining.total_seconds() // 3600)
        minutes = int((remaining.total_seconds() % 3600) // 60)

        console.print("\n[bold green]=== ACTIVE EVENT ===[/]")
        print(f"Event    : {existing['name']}")
        print(f"Details  : {existing['description']}")
        print(f"Time left: {hours}h {minutes}m")
        print("[bold green]====================[/]\n")
        time.sleep(2)

    def apply_bonus_coins(self, amount, event):
        if event and event["type"] == "bonus_coins":
            multiplier = event["data"]["multiplier"]
            bonus = amount * (multiplier - 1)
            console.print(f"[#FDD90C]Coin Frenzy! +{bonus} bonus coins![/]")
            return amount * multiplier
        return amount

    def apply_rare_drops(self, loot_counts, event):
        if event and event["type"] == "rare_items":
            bonus = event["data"]["bonus_items"]
            for item, qty in bonus.items():
                loot_counts[item] = loot_counts.get(item, 0) + qty
                console.print(f"[#7111A8]Rare Drop Festival! +{qty} {item}![/]")
        return loot_counts

    def get_limited_shop_items(self, event):
        if event and event["type"] == "limited_shop":
            return event["data"]["limited_items"]
        return {}


class SoundManager:
    def __init__(self):
        self.enabled = True
        self.settings_filepath = "Database/settings.json"
        os.makedirs("Database", exist_ok=True)
        pygame.mixer.init()
        self.load_settings()

    def load_settings(self):
        if not os.path.exists(self.settings_filepath):
            self._save_settings()
            return
        with open(self.settings_filepath, "r") as f:
            content = f.read()
            if content.strip():
                data = json.loads(content)
                self.enabled = data.get("sound_enabled", True)

    def _save_settings(self):
        with open(self.settings_filepath, "w") as f:
            json.dump({"sound_enabled": self.enabled}, f, indent=4)

    def toggle_sound(self):
        self.enabled = not self.enabled
        self._save_settings()
        status = "ON" if self.enabled else "OFF"
        console.print(f"[bold green]Sound turned {status}![/]")
        time.sleep(1)

    def play_bgm(self):
        if not self.enabled:
            return
        try:
            pygame.mixer.music.load("Sounds/bgm.mp3")
            pygame.mixer.music.set_volume(0.4)
            pygame.mixer.music.play(-1)  # -1 loops forever
        except Exception:
            pass  # silently fail if file missing

    def stop_bgm(self):
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def play_sfx(self, sound_file):
        if not self.enabled:
            return
        try:
            sound = pygame.mixer.Sound(f"Sounds/{sound_file}")
            sound.set_volume(0.7)
            sound.play()
        except Exception:
            pass  # silently fail if file missing


class Settings:
    def __init__(self):
        self.acc_name = "NOT SET"
        self.acc_gender = "NOT SET"
        self.acc_pass = "NOT SET"
        self.acc_username = "NOT SET"
        self.acc_title = "Novice Collector"  # Changes based on level
        self.acc_join_data = "NOT SET"
        self.acc_playtime = 0

    def show(self, sound_manager, save_manager, p):
        while True:
            print("\n=== SETTINGS ===")
            sound_status = "ON" if sound_manager.enabled else "OFF"
            print(f"1. Sound         [{sound_status}]")
            print(f"2. Display (NEW!)")        # future
            print(f"3. Gameplay (v2.4)")       # future
            print(f"4. Account")  # DONE
            print(f"5. Back")
            print("================\n")

            opt = input("Choose an option: ").strip()

            if opt == "1":
                self.sound_settings(sound_manager)
            elif opt == "2":
                print("Display changes are automatically turned on! Still working on more changes and options :>")
            elif opt == "4":
                self.account_manager(save_manager, p)
            elif opt == "5":
                main()
            else:
                print("Coming soon!")
                time.sleep(1)

    def sound_settings(self, sound_manager):
        while True:
            print("\n=== SOUND SETTINGS ===")
            sound_status = "ON" if sound_manager.enabled else "OFF"
            print(f"1. Toggle Sound  [{sound_status}]")
            print(f"2. Back")
            print("======================\n")

            opt = input("Choose an option: ").strip()

            if opt == "1":
                sound_manager.toggle_sound()
            elif opt == "2":
                return
            else:
                print("Invalid option.")
                time.sleep(1)

    def account_manager(self, save_manager, p):
        os.makedirs("Database", exist_ok=True)
        filepath = "Database/accountdata.json"

        default = {
            "username": "NOT SET",
            "name": "NOT SET",
            "gender": "NOT SET",
            "password": "NOT SET",
            "bio": "NOT SET",
            "join_date": "NOT SET",
            "playtime": 0
        }

        acc_data, status = save_manager.load(filepath, default)
        save_manager.handle_status(status, filepath, default)

        if isinstance(acc_data, list):
            acc_data = acc_data[0] if acc_data else default
            save_manager.save(filepath, acc_data)

        title = get_title(p.level)

        # Calculate playtime
        playtime = acc_data.get("playtime", 0)
        hours = playtime // 60
        minutes = playtime % 60

        # Account info
        print(f"\n=== ACCOUNT ===")
        print(f"Username     : {acc_data.get('username', 'NOT SET')}")
        print(f"Display Name : {acc_data.get('name', 'NOT SET')}")
        print(f"Gender       : {acc_data.get('gender', 'NOT SET')}")
        print(f"Title        : {title}")
        print(f"Bio          : {acc_data.get('bio', 'NOT SET')}")
        print(f"Join Date    : {acc_data.get('join_date', 'NOT SET')}")
        print(f"Playtime     : {hours}h {minutes}m")
        print(f"Level        : {p.level}")
        print("===================\n")

        if all(acc_data.get(x) == "NOT SET" for x in ["username", "name", "gender", "password", "bio", "join_date"]):
            inp = input(
                "Your account is not yet fully ready! Would you like to finish setting up? (y/n): ").lower().strip()
            if inp == "y":
                self.setup_account(acc_data, save_manager, p)
            return

        print(f"=== ACTIONS FOR USER {acc_data.get('username', 'NOT SET')}")
        print("1. Update Account")
        print("2. Setup Account")
        print("3. Return")

        choice = input("Please pick an action (1|2|3): ")

        if choice == "1":
            self.update_account(acc_data, save_manager)
        elif choice == "2":
            self.setup_account(acc_data, save_manager, p)
        elif choice == "3":
            time.sleep(2)
            return
        else:
            print("Invalid input")
            return

    # Used to setup/create an account only. use update_account for updating account.

    def setup_account(self, acc_data, save_manager, p):
        join_data = datetime.now().strftime("%B %d, %Y")
        print("\n=== SELECT AN OPTION TO SETUP ===\n"
              "1. Display Name\n"
              "2. Gender\n"
              "3. Password\n"
              "4. Username\n"
              "5. Bio"
              )
        x = input("Pick an option: ")

        if x == "1":
            name = input("Please enter your name: ")

            if acc_data.get('name', 'NOT SET') != "NOT SET":
                print(
                    "You currently have an existing name. Go to 'Update Account' to change it.")
                time.sleep(2)
                return

            if not name.strip():
                print("Name cannot be empty!")
                time.sleep(2)
                return

            print("Hold on tight while we process your info...")
            time.sleep(2)

            acc_data['name'] = name

            # To automatically input join_date.
            if acc_data.get('join_date', 'NOT SET') == "NOT SET":
                acc_data['join_date'] = datetime.now().strftime("%B %d, %Y")

            # Write to file
            save_manager.save("Database/accountdata.json", acc_data)

            print(f"Name set to: {name} ✓")
            time.sleep(2)
            print("Returning...")
            time.sleep(2)
            self.account_manager(save_manager, p)

        elif x == "2":
            gender = input("Please enter your gender: ").upper()

            if acc_data.get('gender', 'NOT SET') != "NOT SET":
                print(
                    "You currently have an existing gender. Go to 'Update Account' to change it.")
                time.sleep(2)
                return

            if not gender.strip():
                print("Gender cannot be empty!")
                time.sleep(2)
                return

            print("Give us a minute while we process your info...")
            time.sleep(2)

            acc_data['gender'] = gender

            # To automatically input join_date.
            if acc_data.get('join_date', 'NOT SET') == "NOT SET":
                acc_data['join_date'] = datetime.now().strftime("%B %d, %Y")

            save_manager.save("Database/accountdata.json", acc_data)

            print(f"Gender set to {gender} ✓")
            time.sleep(1.5)
            print("Returning...")
            time.sleep(2)
            self.account_manager(save_manager, p)

        elif x == "3":
            if acc_data.get('password', 'NOT SET') != "NOT SET":
                print(
                    "You currently have an existing password. Go to 'Update Account' to change it.")
                time.sleep(2)
                return

            password = input("Please enter your desired password: ")

            if not password.strip():
                print("Your password cannot be empty!")
                time.sleep(2)
                return

            print("Processing your info right now...")
            time.sleep(2)

            stored_hash = save_manager.hash_password(password)
            acc_data['password'] = stored_hash

            # To automatically input join_date.
            if acc_data.get('join_date', 'NOT SET') == "NOT SET":
                acc_data['join_date'] = datetime.now().strftime("%B %d, %Y")

            save_manager.save("Database/accountdata.json", acc_data)

            print("Password saved ✓")
            time.sleep(2)

            if acc_data.get('username', 'NOT SET') != 'NOT SET':
                conn = save_manager._get_conn()
                cur = conn.cursor()
                cur.execute("SELECT id FROM users WHERE username = ?",
                            (acc_data.get('username'),))
                already_registered = cur.fetchone()
                conn.close()

                if not already_registered:
                    result1 = save_manager.register_user(
                        acc_data.get('username'), password)
                    if result1["success"]:
                        console.print(
                            f"\n[#FF5E00]⚠️  SAVE YOUR RECOVERY CODE: {result['recovery_code']}[/]")
                        console.print(
                            "[#FF5E00]You will NOT see this again. Write it down![/]")
                        input("Press ENTER once done...")
            else:
                console.print(
                    "[#FCAC00]Tip: Set your username too to activate your recovery code.[/]")
                time.sleep(2)

            print("Returning...")
            time.sleep(2)
            self.account_manager(save_manager, p)

            print("Returning...")
            time.sleep(2)
            self.account_manager(save_manager, p)
        elif x == "4":
            if acc_data.get('username', 'NOT SET') != "NOT SET":
                print(
                    "You currently have an existing username. Unfortunately, you cannot change this anymore.")
                time.sleep(2)
                return

            if acc_data.get('password', 'NOT SET') == "NOT SET":
                print("Please create a password before setting your username.")
                time.sleep(2)
                return

            print(
                "Think about your username carefully. You will not be able to change this after setting it up.")
            time.sleep(2)
            USERNAME = input("Please enter your desired username: ")

            if not USERNAME.strip():
                print("Username cannot be empty!")
                time.sleep(2)
                return

            print("Wait a sec while we take care of your info...")
            time.sleep(2)

            acc_data['username'] = USERNAME

            # To automatically input join_date.
            if acc_data.get('join_date', 'NOT SET') == "NOT SET":
                acc_data['join_date'] = datetime.now().strftime("%B %d, %Y")

            save_manager.save("Database/accountdata.json", acc_data)
            print("Username saved!")
            time.sleep(2)

            if acc_data.get('password', 'NOT SET') != 'NOT SET':
                conn = save_manager._get_conn()
                cur = conn.cursor()
                cur.execute("SELECT id FROM users WHERE username = ?",
                            (acc_data.get('username'),))
                already_registered = cur.fetchone()
                conn.close()

                if not already_registered:
                    plain_password = input(
                        "Re-enter your password to activate your recovery code: ")
                    if save_manager.verify_password(plain_password, acc_data.get('password')):
                        result = save_manager.register_user(
                            acc_data.get('username'), plain_password)
                        if result["success"]:
                            console.print(
                                f"\n[#FF5E00]⚠️  SAVE YOUR RECOVERY CODE: {result['recovery_code']}[/]")
                            console.print(
                                "[#FF5E00]You will NOT see this again. Write it down![/]")
                            input("Press ENTER once done...")
                else:
                    console.print(
                        "[bold red]Incorrect password. Recovery code not generated.[/]")
                    console.print(
                        f"[#FF6B35]Go to Update Account > Password to try again.[/]")
                    time.sleep(2)

            print("Returning...")
            time.sleep(2)
            self.account_manager(save_manager, p)
        elif x == "5":

            if acc_data.get('bio', 'NOT SET') != "NOT SET":
                print(
                    "You currently have an existing bio. Go to 'Update Account' to change it.")

            bio = input("Enter your bio (max 50 characters): ").strip()
            if len(bio) > 50:
                print("Bio too long, buddy. Keep it under 50 characters.")
                time.sleep(2)
                return

            if not bio.strip():
                print(
                    "We're already almost done setting up your account. Bio cannot be empty.")
                time.sleep(2)
                return

            acc_data['bio'] = bio

            # To automatically input join_date.
            if acc_data.get('join_date', 'NOT SET') == "NOT SET":
                acc_data['join_date'] = datetime.now().strftime("%B %d, %Y")

            save_manager.save("Database/accountdata.json", acc_data)

            print(f"Bio set! ✓")
            time.sleep(2)
            print("Returning...")
            time.sleep(2)
            self.account_manager(save_manager, p)

    def update_account(self, acc_data, save_manager):
        password = acc_data.get('password', 'NOT SET')

        clear_screen()

        print(f"\n=== ACCOUNT ===")
        print(f"Username     : {acc_data.get('username', 'NOT SET')}")
        print(f"Display Name : {acc_data.get('name', 'NOT SET')}")
        print(f"Gender       : {acc_data.get('gender', 'NOT SET')}")
        print(f"Bio          : {acc_data.get('bio', 'NOT SET')}")
        print("Password     : ******** (Does not represent the amount of characters in your password.)")
        print("===================\n")

        if password == "NOT SET":
            print("You cannot update your information without having a password.")
            time.sleep(2)
            return

        upd_choice = input(
            "Choose an option to update (ex. username): ").lower().strip()
        if upd_choice == "username":
            print("Your username cannot be changed anymore. Deleting your account is the only way to have a new username.")
            time.sleep(2)
            return

        elif upd_choice == "display name":
            if acc_data.get('name', 'NOT SET') == "NOT SET":
                print("You cannot update your display name if you don't have one yet!")
                time.sleep(2)
                return

            a = input("Please enter your password: ")

            if save_manager.verify_password(a, password):
                new_ds = input("Please enter your new display name: ")
                time.sleep(2)
                print("Updating your information...")
                time.sleep(2)
                acc_data['name'] = new_ds
                save_manager.save("Database/accountdata.json", acc_data)
            else:
                print(
                    "[bold red]The password you entered is incorrect. Please try again.[/]")
                time.sleep(2)
                return
        elif upd_choice == "gender":
            if acc_data.get('gender', 'NOT SET') == "NOT SET":
                print("You cannot update your display name if you don't have one yet!")
                time.sleep(2)
                return

            b = input("Please enter your password: ")

            if save_manager.verify_password(b, password):
                new_gen = input("Please enter your new gender: ")
                time.sleep(2)
                print("Updating your information...")
                time.sleep(2)
                acc_data['gender'] = new_gen
                save_manager.save("Database/accountdata.json", acc_data)
                time.sleep(1)
                print("Info successfully updated ✓")
            else:
                console.print(
                    "[bold red]The password you entered is incorrect. Please try again.[/]")
        elif upd_choice == "bio":
            if acc_data.get('bio', 'NOT SET') == "NOT SET":
                print("You cannot update your bio if you don't even have one!")

            c = input("Please enter your password: ")

            if save_manager.verify_password(c, password):
                new_bio = input("Please enter your new bio (Max 50 chars.): ")
                if len(new_bio) > 50:
                    print("Bio too long. Keep it exactly or under 50 chars.")
                    time.sleep(2)
                    return

                print("Updating your info...")
                time.sleep(2)
                acc_data['bio'] = new_bio
                save_manager.save("Database/accountdata.json", acc_data)
                time.sleep(1)
                print("New bio set!")
            else:
                console.print(
                    "[bold red]The password you entered is incorrect. Please try again.[/]")
        elif upd_choice == "password":
            if acc_data.get('password', 'NOT SET') == "NOT SET":
                print("You don't have a password set yet. Go to 'Setup Account' first.")
                time.sleep(2)
                return

            print("\n=== RESET PASSWORD ===")
            print("1. I know my current password")
            print("2. I forgot my password (use recover code)")
            reset_opt = input("Choose an option (1|2): ").strip()

            if reset_opt == "1":
                old_pass = input("Enter your current password: ")
                if not save_manager.verify_password(old_pass, acc_data['password']):
                    console.print("[bold red]Incorrect password. Returning...[/]")
                    time.sleep(2)
                    return

                new_pass = input("Enter your new desired password: ").strip()
                if not new_pass.strip():
                    print("Your password cannot be empty!")
                    time.sleep(2)
                    return

                clear_screen()
                confirm_pass = input("Confirm new password: ")
                if new_pass != confirm_pass:
                    print("[bold red]Passwords don't match.[/]")
                    time.sleep(2)
                    return

                print("Updating your password...")
                time.sleep(2)
                acc_data['password'] = save_manager.hash_password(new_pass)
                save_manager.save("Database/accountdata.json", acc_data)

                # Also update in SQLite
                username = acc_data.get('username')
                conn = save_manager._get_conn()
                cur = conn.cursor()
                cur.execute("UPDATE users SET password_hash = ? WHERE username = ?",
                            (save_manager.hash_password(new_pass), username))
                conn.commit()
                conn.close()

                console.print("[green1]Password updated successfully![/]")
                time.sleep(2)
                return

            elif reset_opt == "2":
                username = acc_data.get('username', 'NOT SET')
                if username == 'NOT SET':
                    print("Username is required before using recovery codes.")
                    time.sleep(2)
                    return

                print(f"\nEnter your recovery code for user '{username}'.")
                print("(Format: XXXX-XXXX-XXXX)")
                recovery_code = input("Recovery code: ").strip()

                new_pass = input("Enter your new password: ").strip()
                if not new_pass:
                    print("Password cannot be empty.")
                    time.sleep(2)
                    return

                clear_screen()
                confirm_pass = input("Confirm password: ").strip()
                if new_pass != confirm_pass:
                    console.print("[bold red]Passwords don't match.[/]")
                    time.sleep(2)
                    return

                print("Verifying recovery code...")
                time.sleep(2)

                result = save_manager.reset_password(
                    username, recovery_code, new_pass)

                if result["success"]:
                    # Sync both in SQLite and accoundata.json
                    acc_data['password'] = save_manager.hash_password(new_pass)
                    save_manager.save("Database/accountdata.json", acc_data)

                    console.print("[green1]Password reset successful.[/]")
                    console.print(
                        f"[#FF5E00]Your NEW RECOVERY CODE: {result['new_recovery_code']}[/]")
                    console.print("[#FF5E00]Save this somewhere safe.[/]")
                    input("Press ENTER once done...")
                else:
                    console.print(f"[bold red]Failed: {result['error']}[/]")
        else:
            print("Invalid option")
            time.sleep(1)


class SaveManager:
    def __init__(self):
        os.makedirs("Database", exist_ok=True)
        self._init_user_db()  # NEW: sets up Database/users.db on first launch

    # -------------------------------------------------------------------------
    # EXISTING: File save/load system (JSON + .hash) — UNTOUCHED
    # -------------------------------------------------------------------------

    def _generate_hash(self, data):
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(json_str.encode()).hexdigest()

    def _make_writable(self, filepath):
        if os.path.exists(filepath):
            os.chmod(filepath, stat.S_IWRITE)

    def _make_readonly(self, filepath):
        if os.path.exists(filepath):
            os.chmod(filepath, stat.S_IREAD)

    def save(self, filepath, data):
        hash_filepath = filepath.replace(".json", ".hash")

        self._make_writable(filepath)
        self._make_writable(hash_filepath)

        with open(filepath, "w") as a:
            json.dump(data, a, indent=4)

        with open(hash_filepath, "w") as b:
            b.write(self._generate_hash(data))

        self._make_readonly(filepath)
        self._make_readonly(hash_filepath)

    def load(self, filepath, default=None):
        hash_filepath = filepath.replace(".json", ".hash")

        if not os.path.exists(filepath):
            return default, "missing"

        if not os.path.exists(hash_filepath):
            return default, "tampered"

        with open(filepath, "r") as d:
            content = d.read()
            if not content.strip():
                return default, "empty"
            data = json.loads(content)

        with open(hash_filepath, "r") as e:
            stored_hash = e.read().strip()

        if self._generate_hash(data) != stored_hash:
            return default, "tampered"

        return data, "ok"

    def delete_save(self, filepath: str) -> bool:
        """
        Deletes a JSON save file and its corresponding .hash file.

        Returns:
            True  - If the JSON or hash file was deleted.
            False - If neither file existed.
        """
        hash_filepath = filepath.replace(".json", ".hash")
        deleted = False

        for path in (filepath, hash_filepath):
            if os.path.exists(path):
                self._make_writable(path)
                os.remove(path)
                deleted = True

        return deleted

    def handle_status(self, status, filepath, default):
        if status == "tampered":
            console.print(
                f"[bold red]Warning! {filepath} has been tampered with![/]")
            console.print("[bold red]Resetting corrupted file to default...[/]")
            self.save(filepath, default)
            time.sleep(2)
        elif status == "missing":
            self.save(filepath, default)

    # -------------------------------------------------------------------------
    # EXISTING: Password hashing — UNTOUCHED
    # -------------------------------------------------------------------------

    def hash_password(self, password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    def verify_password(self, plain_password: str, stored_hash: str) -> bool:
        return bcrypt.checkpw(plain_password.encode(), stored_hash.encode())

    # -------------------------------------------------------------------------
    # NEW: SQLite user auth + recovery code system
    # Lives in Database/users.db — separate from your JSON save files
    # -------------------------------------------------------------------------

    _DB_PATH = "Database/users.db"

    def _get_conn(self):
        return sqlite3.connect(self._DB_PATH)

    def _init_user_db(self):
        """Creates the users table if it doesn't exist yet. Runs silently on startup."""
        conn = self._get_conn()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                recovery_code_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()

    def _hash_recovery_code(self, code: str) -> str:
        """Normalizes (uppercase, stripped) and hashes the recovery code before storing."""
        return hashlib.sha256(code.strip().upper().encode()).hexdigest()

    def _generate_recovery_code(self) -> str:
        """Generates a human-readable code like XK92-BWPT-47MZ."""
        alphabet = string.ascii_uppercase + string.digits
        groups = ["".join(secrets.choice(alphabet)
                          for _ in range(4)) for _ in range(3)]
        return "-".join(groups)

    def register_user(self, username: str, password: str) -> dict:
        """
        Registers a new user in Database/users.db.

        Call this when the player first sets their username + password
        (inside Settings.setup_account, options 3 and 4).

        Returns:
            { "success": True,  "recovery_code": "XK92-BWPT-47MZ" }
            { "success": False, "error": "Username already taken." }

        ⚠️  Show recovery_code to the player ONCE with a clear warning to save it.
        """
        conn = self._get_conn()
        cur = conn.cursor()

        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            conn.close()
            return {"success": False, "error": "Username already taken."}

        recovery_code = self._generate_recovery_code()

        cur.execute(
            "INSERT INTO users (username, password_hash, recovery_code_hash) VALUES (?, ?, ?)",
            (username, self.hash_password(password),
             self._hash_recovery_code(recovery_code))
        )
        conn.commit()
        conn.close()

        return {"success": True, "recovery_code": recovery_code}

    def login_user(self, username: str, password: str) -> dict:
        """
        Verifies username + password against Database/users.db.

        Use this if you add a login screen before the main menu.

        Returns:
            { "success": True }
            { "success": False, "error": "User not found." }
            { "success": False, "error": "Incorrect password." }
        """
        conn = self._get_conn()
        cur = conn.cursor()
        cur.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        conn.close()

        if not row:
            return {"success": False, "error": "User not found."}
        if not self.verify_password(password, row[0]):
            return {"success": False, "error": "Incorrect password."}

        return {"success": True}

    def reset_password(self, username: str, recovery_code: str, new_password: str) -> dict:
        """
        Resets a player's password using their recovery code.
        Automatically generates and stores a NEW recovery code after success —
        the old code is permanently invalidated.

        Hook this into Settings under 'Forgot Password' or a new menu option.

        Returns:
            { "success": True,  "new_recovery_code": "NEW-CODE-HERE" }
            { "success": False, "error": "User not found." }
            { "success": False, "error": "Invalid recovery code." }

        ⚠️  Show new_recovery_code to the player immediately and tell them to save it.
        """
        conn = self._get_conn()
        cur = conn.cursor()

        cur.execute(
            "SELECT recovery_code_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()

        if not row:
            conn.close()
            return {"success": False, "error": "User not found."}

        if self._hash_recovery_code(recovery_code) != row[0]:
            conn.close()
            return {"success": False, "error": "Invalid recovery code."}

        new_recovery_code = self._generate_recovery_code()

        cur.execute(
            "UPDATE users SET password_hash = ?, recovery_code_hash = ? WHERE username = ?",
            (self.hash_password(new_password),
             self._hash_recovery_code(new_recovery_code), username)
        )
        conn.commit()
        conn.close()

        return {"success": True, "new_recovery_code": new_recovery_code}


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def log_error(error, location="Unknown"):
    os.makedirs("Database/upds", exist_ok=True)
    filepath = "Database/upds/Pokepy Logs.txt"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(filepath, "a") as f:
        f.write(f"[{timestamp}] ERROR in {location}:\n")
        f.write(f"{traceback.format_exc()}\n")
        f.write("-" * 50 + "\n")

    console.print("[bold red]Something went wrong! The error has been logged.[/]")
    console.print("[bold red]Please report this to lugasan.pydevelopments@gmail.com[/]")
    time.sleep(2)


def startup():
    startup = datetime.now().strftime("%H:%M:%S")
    print(f"Your startup time is: {startup}")
    time.sleep(1)
    pass


# MAIN

def main():
    session_start = datetime.now()
    save_manager = SaveManager()
    Cpack = Pack()
    p = Player(save_manager)
    Ipack = ItemPack()
    shop = Shop()
    events = SpecialEvents()
    sound_manager = SoundManager()
    settings = Settings()
    active_event = events.check_event()
    p.load_progress(save_manager)
    sound_manager.play_bgm()
    while True:
        clear_screen()
        print("Hello! Welcome to Pokepy by PyDevelopments! Version 2.3.0")
        time.sleep(0.5)
        print(
            "1. Open a pack\n"
            "2. Player Stats\n"
            "3. View Inventory/Collection\n"
            "4. Daily Reward\n"
            "5. Modify Cards\n"
            "6. Special Events\n"
            "7. Shop\n"
            "8. Card Trade & Selling\n"
            "9. Card Statistics\n"
            "10. About & Credits\n"
            "11. Settings (NEW OPTION!)\n"
            "12. Exit"
        )
        try:
            x = input("Choose an option: ")
            if x == '1':
                print(
                    "1. Card Pack\n"
                    "2. Item Pack\n"
                )
                c = input("Choose a pack: ")
                if c == '1':
                    sound_manager.play_sfx("pack_open.mp3")
                    Cpack.verify(save_manager)
                    cards, pack_value = Cpack.open_pack()
                    print("Nice! You opened a pack. Here's what you got:")
                    time.sleep(2)
                    for i, card in enumerate(cards):
                        print(f"{i+1}. {card}")
                    print(f"Total pack value: ${pack_value}")
                    time.sleep(2)
                    p.add_cards(cards, save_manager)
                    time.sleep(1)
                    p.gain_exp(100, save_manager)
                    coins1 = events.apply_bonus_coins(50, active_event)
                    p.add_coins(coins1, save_manager)
                    print()  # Blank Line
                    input("Press ENTER to continue...")
                elif c == '2':
                    item = Ipack.open_Ipack()
                    sound_manager.play_sfx("pack_open.mp3")
                    Ipack.verify(save_manager)
                    print("Nice! Here are the items you got:")
                    time.sleep(1.5)
                    item_counts = {}
                    for x, items in enumerate(item):
                        print(f"{x+1}. {items.Icard}")
                    for card in item:
                        name = card.Icard
                        item_counts[name] = item_counts.get(name, 0) + 1
                    print("You may use these items to upgrade your cards.")
                    p.gain_exp(75, save_manager)
                    coins2 = events.apply_bonus_coins(25, active_event)
                    p.add_coins(coins2, save_manager)
                    p.auto_addItems(item_counts, save_manager)
                    input("Press ENTER to continue playing...")
            elif x == "2":
                p.show_stats(save_manager)
                input("Press ENTER to continue...")
            elif x == "3":
                print(
                    "1. View Card Collection\n"
                    "2. View Item Inventory\n"
                )
                opt = input("Please pick an option: ")
                if opt == '1':
                    p.view_collection(save_manager)
                    input("Press ENTER to continue playing...")
                elif opt == '2':
                    p.view_items(save_manager)
                    input("Press ENTER to continue playing...")
                else:
                    pass
            elif x == "4":
                p.claim_daily(Cpack, save_manager)
            elif x == "5":
                coins_filepath = "Database/coinsdata.json"
                current_coins = 0
                if os.path.exists(coins_filepath):
                    with open(coins_filepath, "r") as f:
                        content = f.read()
                        if content.strip():
                            current_coins = json.loads(content)["coins"]

                p.upgrade_card(current_coins, save_manager)
            elif x == "6":
                events.show_active_event()

                if active_event and active_event["type"] == "limited shop":
                    console.print(
                        "[#180BC9]Flash Sale is active! Visit the shop to see limited items![/]")
                    go_shop = input("Go to shop now? (y/n): ").strip().lower()
                    if go_shop == "y":
                        shop.cts(p, events, active_event, save_manager)
                    else:
                        print(active_event["type"])

                input("Press ENTER to continue...")
            elif x == "7":
                shop.cts(p, events, active_event, save_manager)
                input("Press ENTER to continue...")
            elif x == "8":
                p.trade_sell_cards(save_manager)
                time.sleep(2)
                input("Press ENTER to continue...")
            elif x == "9":
                p.show_card_stats(save_manager)
                input("Press ENTER to continue...")
            elif x == "10":
                p.show_about()
                time.sleep(2)
                input("Press ENTER to continue...")
            elif x == "11":
                settings.show(sound_manager, save_manager, p)
            elif x == "12":

                session_end = datetime.now()
                session_minutes = int(
                    (session_end - session_start).total_seconds() / 60)

                playtime_data, status = save_manager.load(
                    "Database/accountdata.json", {})
                total_playtime = playtime_data.get(
                    "playtime", 0) + session_minutes
                playtime_data["playtime"] = total_playtime
                save_manager.save("Database/accountdata.json", playtime_data)

                print("Thank you for playing! See you again!")
                sound_manager.stop_bgm()
                time.sleep(2)
                sys.exit()
        except (Exception, KeyboardInterrupt) as e:
            log_error(e, location=f"Menu option {x}")
            input("Press ENTER to restart...")
            time.sleep(2)


if __name__ == '__main__':
    startup()
    main()
