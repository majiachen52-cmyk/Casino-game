import itertools
import json
import os
import random
import sys
from datetime import datetime

import pygame

pygame.init()

VW, VH = 640, 360
SCALE = 2
WINDOW = pygame.display.set_mode((VW * SCALE, VH * SCALE))
pygame.display.set_caption("Pixel Casino Collection")
CANVAS = pygame.Surface((VW, VH))
CLOCK = pygame.time.Clock()
FPS = 60

BLACK = (14, 12, 20)
WHITE = (246, 244, 232)
CREAM = (255, 247, 218)
PANEL = (25, 24, 34)
PANEL_2 = (35, 35, 47)
DARK_RED = (86, 22, 36)
RED = (197, 48, 61)
LIGHT_RED = (239, 91, 94)
DARK_GREEN = (10, 48, 37)
GREEN = (18, 103, 65)
LIGHT_GREEN = (40, 148, 86)
GOLD = (239, 192, 74)
DARK_GOLD = (128, 78, 28)
BLUE = (53, 101, 174)
LIGHT_BLUE = (83, 148, 222)
PURPLE = (105, 65, 166)
ORANGE = (205, 116, 48)
GRAY = (116, 118, 130)
DARK_GRAY = (47, 46, 57)
BROWN = (92, 54, 37)
SKIN = (236, 184, 142)
INPUT_BG = (238, 235, 218)

DEFAULT_CHIPS = 5000
MIN_CHIPS = 100
MAX_CHIPS = 9_999_999
PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pixel_casino_profile.json")
OLD_PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pixel_holdem_profile.json")

RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
SUITS = ["S", "H", "D", "C"]
RANK_VALUE = {rank: i + 2 for i, rank in enumerate(RANKS)}

HOLDEM_TABLES = [
    {"name": "初级场", "sb": 25, "bb": 50, "color": (54, 142, 82)},
    {"name": "中级场", "sb": 100, "bb": 200, "color": (48, 105, 178)},
    {"name": "高级场", "sb": 500, "bb": 1000, "color": (153, 54, 66)},
]

ACHIEVEMENTS = [
    {"id": "first_game", "title": "欢迎光临", "desc": "完成任意一局游戏", "xp": 25},
    {"id": "first_win", "title": "开门红", "desc": "第一次战胜荷官", "xp": 50},
    {"id": "tour", "title": "全能玩家", "desc": "玩过全部五种游戏", "xp": 150},
    {"id": "streak3", "title": "手感火热", "desc": "连续赢下 3 局", "xp": 90},
    {"id": "streak5", "title": "不可阻挡", "desc": "连续赢下 5 局", "xp": 170},
    {"id": "bank10k", "title": "第一桶金", "desc": "筹码达到 10,000", "xp": 100},
    {"id": "bank25k", "title": "赌场新星", "desc": "筹码达到 25,000", "xp": 180},
    {"id": "veteran", "title": "常客", "desc": "完成 25 局", "xp": 120},
    {"id": "century", "title": "百局玩家", "desc": "完成 100 局", "xp": 350},
    {"id": "holdem_win", "title": "河牌赢家", "desc": "赢下一局无限注德州扑克", "xp": 70},
    {"id": "holdem_allin", "title": "孤注一掷", "desc": "德州扑克全下并获胜", "xp": 120},
    {"id": "holdem_flush", "title": "五张同色", "desc": "德州扑克用同花或更高牌型获胜", "xp": 130},
    {"id": "baccarat_win", "title": "庄闲之间", "desc": "赢下一局百家乐", "xp": 60},
    {"id": "baccarat_tie", "title": "罕见和局", "desc": "押中百家乐和局", "xp": 180},
    {"id": "blackjack_natural", "title": "Blackjack!", "desc": "拿到天然 21 点", "xp": 140},
    {"id": "blackjack_split", "title": "分牌大师", "desc": "分牌后至少赢下一手", "xp": 130},
    {"id": "blackjack_five", "title": "五龙", "desc": "五张牌不爆并获胜", "xp": 160},
    {"id": "zjh_win", "title": "第一把金花", "desc": "赢下一局炸金花", "xp": 70},
    {"id": "zjh_flush", "title": "金色三张", "desc": "炸金花用同花或更高牌型获胜", "xp": 150},
    {"id": "zjh_baozi", "title": "豹子", "desc": "炸金花拿到三条", "xp": 220},
    {"id": "dice_win", "title": "幸运骰子", "desc": "赢下一局骰子", "xp": 50},
    {"id": "dice_exact", "title": "神算子", "desc": "押中指定点数", "xp": 130},
    {"id": "dice_triple", "title": "三颗一样", "desc": "押中任意围骰", "xp": 220},
    {"id": "big_win", "title": "大赢家", "desc": "单局净赢至少 10,000", "xp": 250},
]
ACH_BY_ID = {a["id"]: a for a in ACHIEVEMENTS}


def find_font_path():
    paths = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ]
    for path in paths:
        if os.path.exists(path):
            return path
    for name in ["microsoft yahei", "simhei", "pingfang sc", "noto sans cjk sc", "dejavu sans"]:
        path = pygame.font.match_font(name)
        if path:
            return path
    return None


FONT_PATH = find_font_path()
FONT_CACHE = {}
TEXT_QUEUE = []


def font(size, bold=False):
    key = (size, bold)
    if key not in FONT_CACHE:
        f = pygame.font.Font(FONT_PATH, size) if FONT_PATH else pygame.font.Font(None, size)
        f.set_bold(bold)
        FONT_CACHE[key] = f
    return FONT_CACHE[key]


def text(surface, value, x, y, size=13, color=WHITE, center=False, bold=False, shadow=False):
    value = str(value)
    if surface is CANVAS and SCALE > 1:
        render_font = font(max(1, size * SCALE), bold)
        image = render_font.render(value, True, color)
        rect = image.get_rect()
        if center:
            rect.center = (int(x * SCALE), int(y * SCALE))
        else:
            rect.topleft = (int(x * SCALE), int(y * SCALE))
        shadow_image = render_font.render(value, True, BLACK) if shadow else None
        TEXT_QUEUE.append((shadow_image, image, rect, shadow))
        logical = pygame.Rect(0, 0, max(1, rect.width // SCALE), max(1, rect.height // SCALE))
        if center:
            logical.center = (x, y)
        else:
            logical.topleft = (x, y)
        return logical
    image = font(size, bold).render(value, True, color)
    rect = image.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    if shadow:
        surface.blit(font(size, bold).render(value, True, BLACK), rect.move(2, 2))
    surface.blit(image, rect)
    return rect


def wrapped(surface, value, rect, size=11, color=WHITE, max_lines=3, center=False):
    measure_font = font(max(1, size * SCALE) if surface is CANVAS and SCALE > 1 else size)
    width_limit = rect.width * SCALE if surface is CANVAS and SCALE > 1 else rect.width
    lines, line = [], ""
    for char in str(value):
        test = line + char
        if measure_font.size(test)[0] <= width_limit:
            line = test
        else:
            if line:
                lines.append(line)
            line = char
    if line:
        lines.append(line)
    y = rect.y
    logical_height = max(1, measure_font.get_height() // SCALE) if surface is CANVAS and SCALE > 1 else measure_font.get_height()
    for current in lines[:max_lines]:
        if center:
            text(surface, current, rect.centerx, y + logical_height // 2, size, color, True)
        else:
            text(surface, current, rect.x, y, size, color)
        y += logical_height + 1


def flush_crisp_text():
    for shadow_image, image, rect, has_shadow in TEXT_QUEUE:
        if has_shadow and shadow_image is not None:
            WINDOW.blit(shadow_image, rect.move(2 * SCALE, 2 * SCALE))
        WINDOW.blit(image, rect)
    TEXT_QUEUE.clear()


def button(surface, rect, label, mouse, enabled=True, color=BLUE, size=11):
    hovered = enabled and rect.collidepoint(mouse)
    fill = LIGHT_BLUE if hovered else color
    if not enabled:
        fill = DARK_GRAY
    pygame.draw.rect(surface, BLACK, rect.move(3, 3))
    pygame.draw.rect(surface, fill, rect)
    pygame.draw.rect(surface, WHITE if enabled else GRAY, rect, 2)
    text(surface, label, rect.centerx, rect.centery, size, WHITE if enabled else GRAY, True, True)


def input_box(surface, rect, value, active, label=""):
    if label:
        text(surface, label, rect.x, rect.y - 15, 10, CREAM, False, True)
    pygame.draw.rect(surface, BLACK, rect.move(2, 2))
    pygame.draw.rect(surface, INPUT_BG, rect)
    pygame.draw.rect(surface, GOLD if active else GRAY, rect, 2)
    text(surface, value or "0", rect.centerx, rect.centery, 12, BLACK, True, True)


def panel(surface, rect, border=GOLD, fill=PANEL):
    pygame.draw.rect(surface, BLACK, rect.move(3, 3))
    pygame.draw.rect(surface, fill, rect)
    pygame.draw.rect(surface, border, rect, 2)


def make_deck(decks=1):
    cards = [(rank, suit) for _ in range(decks) for suit in SUITS for rank in RANKS]
    random.shuffle(cards)
    return cards


def draw_suit(surface, suit, center, color, scale=1):
    x, y = center
    s = scale
    if suit == "H":
        pygame.draw.circle(surface, color, (x - 4 * s, y - 3 * s), 4 * s)
        pygame.draw.circle(surface, color, (x + 4 * s, y - 3 * s), 4 * s)
        pygame.draw.polygon(surface, color, [(x - 8 * s, y), (x + 8 * s, y), (x, y + 11 * s)])
    elif suit == "D":
        pygame.draw.polygon(surface, color, [(x, y - 11 * s), (x + 8 * s, y), (x, y + 11 * s), (x - 8 * s, y)])
    elif suit == "C":
        pygame.draw.circle(surface, color, (x, y - 6 * s), 5 * s)
        pygame.draw.circle(surface, color, (x - 6 * s, y), 5 * s)
        pygame.draw.circle(surface, color, (x + 6 * s, y), 5 * s)
        pygame.draw.rect(surface, color, (x - 2 * s, y, 4 * s, 11 * s))
        pygame.draw.rect(surface, color, (x - 6 * s, y + 8 * s, 12 * s, 3 * s))
    else:
        pygame.draw.circle(surface, color, (x - 4 * s, y + 2 * s), 4 * s)
        pygame.draw.circle(surface, color, (x + 4 * s, y + 2 * s), 4 * s)
        pygame.draw.polygon(surface, color, [(x - 8 * s, y + 2 * s), (x + 8 * s, y + 2 * s), (x, y - 11 * s)])
        pygame.draw.rect(surface, color, (x - 2 * s, y + 2 * s, 4 * s, 11 * s))
        pygame.draw.rect(surface, color, (x - 6 * s, y + 10 * s, 12 * s, 3 * s))


def draw_card(surface, card, x, y, hidden=False, small=False, selected=False):
    w, h = (38, 54) if small else (46, 64)
    rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(surface, BLACK, rect.move(3, 3))
    if hidden:
        pygame.draw.rect(surface, DARK_RED, rect)
        pygame.draw.rect(surface, CREAM, rect, 2)
        pygame.draw.rect(surface, RED, (x + 5, y + 5, w - 10, h - 10))
        for py in range(y + 8, y + h - 5, 8):
            for px in range(x + 8, x + w - 5, 8):
                pygame.draw.rect(surface, GOLD, (px, py, 3, 3))
        return
    rank, suit = card
    suit_color = RED if suit in ("H", "D") else BLACK
    pygame.draw.rect(surface, CREAM, rect)
    pygame.draw.rect(surface, GOLD if selected else BLACK, rect, 3 if selected else 2)
    text(surface, rank, x + 4, y + 2, 11 if small else 13, suit_color, False, True)
    draw_suit(surface, suit, (x + w // 2, y + int(h * 0.62)), suit_color, 1)


def draw_chip(surface, x, y, color):
    pygame.draw.circle(surface, BLACK, (x + 2, y + 2), 9)
    pygame.draw.circle(surface, color, (x, y), 9)
    pygame.draw.circle(surface, WHITE, (x, y), 6, 2)
    pygame.draw.rect(surface, WHITE, (x - 1, y - 8, 3, 4))
    pygame.draw.rect(surface, WHITE, (x - 1, y + 5, 3, 4))
    pygame.draw.rect(surface, WHITE, (x - 8, y - 1, 4, 3))
    pygame.draw.rect(surface, WHITE, (x + 5, y - 1, 4, 3))


def draw_dealer(surface, x=320, y=52):
    pygame.draw.rect(surface, BLACK, (x - 28, y - 12, 56, 35))
    pygame.draw.rect(surface, BROWN, (x - 23, y - 17, 46, 13))
    pygame.draw.rect(surface, BROWN, (x - 32, y - 8, 64, 7))
    pygame.draw.rect(surface, SKIN, (x - 21, y - 4, 42, 27))
    pygame.draw.rect(surface, BLACK, (x - 17, y + 4, 6, 3))
    pygame.draw.rect(surface, BLACK, (x + 11, y + 4, 6, 3))
    pygame.draw.rect(surface, WHITE, (x - 28, y + 23, 56, 15))
    pygame.draw.polygon(surface, RED, [(x - 7, y + 25), (x + 7, y + 25), (x, y + 33)])
    pygame.draw.rect(surface, BLACK, (x - 31, y + 36, 62, 5))


def draw_die(surface, value, x, y, size=48, selected=False):
    rect = pygame.Rect(x, y, size, size)
    pygame.draw.rect(surface, BLACK, rect.move(4, 4))
    pygame.draw.rect(surface, CREAM, rect)
    pygame.draw.rect(surface, GOLD if selected else BLACK, rect, 3)
    p = size // 4
    points = {
        1: [(2, 2)],
        2: [(1, 1), (3, 3)],
        3: [(1, 1), (2, 2), (3, 3)],
        4: [(1, 1), (3, 1), (1, 3), (3, 3)],
        5: [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)],
        6: [(1, 1), (3, 1), (1, 2), (3, 2), (1, 3), (3, 3)],
    }
    for cx, cy in points[value]:
        pygame.draw.circle(surface, RED if value == 1 else BLACK, (x + cx * p, y + cy * p), max(3, size // 12))


def clamp_int(value, low, high, fallback):
    try:
        return max(low, min(high, int(value)))
    except (ValueError, TypeError):
        return fallback


# ---------- Texas Hold'em helpers ----------
def straight_high(values):
    unique = sorted(set(values), reverse=True)
    if 14 in unique:
        unique.append(1)
    for i in range(len(unique) - 4):
        group = unique[i:i + 5]
        if group[0] - group[4] == 4:
            return group[0]
    return 0


def evaluate_five(cards):
    values = sorted((RANK_VALUE[r] for r, s in cards), reverse=True)
    suits = [s for r, s in cards]
    counts = {v: values.count(v) for v in set(values)}
    groups = sorted(counts.items(), key=lambda item: (item[1], item[0]), reverse=True)
    flush = len(set(suits)) == 1
    straight = straight_high(values)
    if flush and straight:
        return 8, straight
    if groups[0][1] == 4:
        four = groups[0][0]
        return 7, four, max(v for v in values if v != four)
    trips = sorted((v for v, c in counts.items() if c == 3), reverse=True)
    pairs = sorted((v for v, c in counts.items() if c == 2), reverse=True)
    if trips and pairs:
        return 6, trips[0], pairs[0]
    if flush:
        return 5, *values
    if straight:
        return 4, straight
    if trips:
        kickers = sorted((v for v in values if v != trips[0]), reverse=True)[:2]
        return 3, trips[0], *kickers
    if len(pairs) >= 2:
        kicker = max(v for v in values if v not in pairs[:2])
        return 2, pairs[0], pairs[1], kicker
    if pairs:
        kickers = sorted((v for v in values if v != pairs[0]), reverse=True)[:3]
        return 1, pairs[0], *kickers
    return 0, *values


def best_hand(cards):
    return max(evaluate_five(combo) for combo in itertools.combinations(cards, 5))


def holdem_name(score):
    return ["高牌", "一对", "两对", "三条", "顺子", "同花", "葫芦", "四条", "同花顺"][score[0]]


def estimate_equity(hole, community, samples=60):
    known = set(hole + community)
    remaining = [(r, s) for s in SUITS for r in RANKS if (r, s) not in known]
    board_needed = 5 - len(community)
    wins = ties = 0
    for _ in range(samples):
        drawn = random.sample(remaining, 2 + board_needed)
        opponent = drawn[:2]
        board = community + drawn[2:]
        own = best_hand(hole + board)
        other = best_hand(opponent + board)
        wins += own > other
        ties += own == other
    return (wins + ties * 0.5) / samples


# ---------- Three-card poker helpers ----------
def zjh_score(cards):
    values = sorted((RANK_VALUE[r] for r, s in cards), reverse=True)
    suits = [s for r, s in cards]
    counts = {v: values.count(v) for v in set(values)}
    flush = len(set(suits)) == 1
    wheel = set(values) == {14, 2, 3}
    straight = wheel or (values[0] - values[2] == 2 and len(set(values)) == 3)
    straight_value = 3 if wheel else values[0]
    if 3 in counts.values():
        return 5, max(counts)
    if flush and straight:
        return 4, straight_value
    if flush:
        return 3, *values
    if straight:
        return 2, straight_value
    pair_values = [v for v, c in counts.items() if c == 2]
    if pair_values:
        pair = pair_values[0]
        kicker = next(v for v in values if v != pair)
        return 1, pair, kicker
    return 0, *values


def zjh_name(score):
    return ["单张", "对子", "顺子", "同花", "同花顺", "豹子"][score[0]]


# ---------- Blackjack helpers ----------
def bj_total(cards):
    total = 0
    aces = 0
    for rank, suit in cards:
        if rank == "A":
            total += 11
            aces += 1
        elif rank in ("J", "Q", "K"):
            total += 10
        else:
            total += int(rank)
    while total > 21 and aces:
        total -= 10
        aces -= 1
    soft = aces > 0
    return total, soft


def bj_natural(cards):
    return len(cards) == 2 and bj_total(cards)[0] == 21


# ---------- Profile ----------
def new_profile():
    return {
        "chips": DEFAULT_CHIPS,
        "starting_chips": DEFAULT_CHIPS,
        "unlocked": {},
        "stats": {
            "rounds": 0,
            "wins": 0,
            "losses": 0,
            "ties": 0,
            "current_streak": 0,
            "best_streak": 0,
            "biggest_win": 0,
            "biggest_balance": DEFAULT_CHIPS,
            "xp": 0,
            "visited_games": [],
            "game_rounds": {g: 0 for g in ["holdem", "baccarat", "blackjack", "zjh", "dice"]},
            "game_wins": {g: 0 for g in ["holdem", "baccarat", "blackjack", "zjh", "dice"]},
        },
    }


class AchievementManager:
    def __init__(self, app):
        self.app = app
        self.queue = []
        self.active = None
        self.started = 0
        self.ends = 0

    def unlock(self, achievement_id):
        if achievement_id in self.app.profile["unlocked"]:
            return
        achievement = ACH_BY_ID[achievement_id]
        self.app.profile["unlocked"][achievement_id] = datetime.now().strftime("%Y-%m-%d")
        self.app.profile["stats"]["xp"] += achievement["xp"]
        self.queue.append(achievement_id)
        self.app.save()

    def check_common(self):
        s = self.app.profile["stats"]
        checks = {
            "first_game": s["rounds"] >= 1,
            "first_win": s["wins"] >= 1,
            "tour": len(s["visited_games"]) >= 5,
            "streak3": s["best_streak"] >= 3,
            "streak5": s["best_streak"] >= 5,
            "bank10k": self.app.chips >= 10_000,
            "bank25k": self.app.chips >= 25_000,
            "veteran": s["rounds"] >= 25,
            "century": s["rounds"] >= 100,
            "big_win": s["biggest_win"] >= 10_000,
        }
        for aid, okay in checks.items():
            if okay:
                self.unlock(aid)

    def update(self):
        now = pygame.time.get_ticks()
        if self.active and now >= self.ends:
            self.active = None
        if not self.active and self.queue:
            self.active = self.queue.pop(0)
            self.started = now
            self.ends = now + 3200

    def draw(self, surface):
        if not self.active:
            return
        a = ACH_BY_ID[self.active]
        now = pygame.time.get_ticks()
        elapsed = now - self.started
        remaining = self.ends - now
        x = 366
        if elapsed < 250:
            x = 640 - int(274 * elapsed / 250)
        elif remaining < 250:
            x = 366 + int(274 * (250 - remaining) / 250)
        rect = pygame.Rect(x, 12, 260, 58)
        pygame.draw.rect(surface, BLACK, rect.move(3, 3))
        pygame.draw.rect(surface, (38, 43, 56), rect)
        pygame.draw.rect(surface, GOLD, rect, 2)
        pygame.draw.circle(surface, GOLD, (x + 28, 41), 17)
        pygame.draw.circle(surface, BLACK, (x + 28, 41), 10)
        text(surface, "★", x + 28, 41, 13, WHITE, True, True)
        text(surface, "成就已解锁", x + 53, 20, 9, GOLD, False, True)
        text(surface, a["title"], x + 53, 34, 13, WHITE, False, True)
        text(surface, f"+{a['xp']} XP", x + 218, 48, 9, CREAM, True, True)


class CasinoApp:
    def __init__(self):
        self.profile = self.load()
        self.chips = int(self.profile.get("chips", DEFAULT_CHIPS))
        self.starting_chips = DEFAULT_CHIPS
        self.bet_input = "100"
        self.active_input = None
        self.scene = "lobby"
        self.message = "选择一款游戏"
        self.profile_scroll = 0
        self.profile_return_scene = "lobby"
        self.achievements = AchievementManager(self)
        self.holdem = HoldemGame(self)
        self.baccarat = BaccaratGame(self)
        self.blackjack = BlackjackGame(self)
        self.zjh = ZhaJinHuaGame(self)
        self.dice = DiceGame(self)
        self.current_game = None

    def load(self):
        profile = new_profile()
        source = PROFILE_PATH if os.path.exists(PROFILE_PATH) else OLD_PROFILE_PATH
        try:
            with open(source, "r", encoding="utf-8") as f:
                data = json.load(f)
            if source == PROFILE_PATH:
                profile.update({k: data[k] for k in ("chips", "starting_chips") if k in data})
                if isinstance(data.get("unlocked"), dict):
                    profile["unlocked"].update(data["unlocked"])
                if isinstance(data.get("stats"), dict):
                    for key, value in data["stats"].items():
                        if key in ("game_rounds", "game_wins") and isinstance(value, dict):
                            profile["stats"][key].update(value)
                        elif key in profile["stats"]:
                            profile["stats"][key] = value
            else:
                old_stats = data.get("stats", {})
                old_unlocks = data.get("unlocked", {})
                mapping = {
                    "first_hand": "first_game",
                    "first_win": "first_win",
                    "all_in_win": "holdem_allin",
                    "flush": "holdem_flush",
                    "straight_flush": "holdem_flush",
                }
                for old_id, date in old_unlocks.items():
                    new_id = mapping.get(old_id)
                    if new_id:
                        profile["unlocked"][new_id] = date
                profile["stats"]["xp"] = int(old_stats.get("xp", 0))
                old_hands = int(old_stats.get("hands", 0))
                old_wins = int(old_stats.get("wins", 0))
                profile["stats"]["rounds"] = old_hands
                profile["stats"]["wins"] = old_wins
                profile["stats"]["losses"] = int(old_stats.get("losses", 0))
                profile["stats"]["ties"] = int(old_stats.get("ties", 0))
                profile["stats"]["game_rounds"]["holdem"] = old_hands
                profile["stats"]["game_wins"]["holdem"] = old_wins
                if old_hands:
                    profile["stats"]["visited_games"] = ["holdem"]
        except (OSError, ValueError, TypeError):
            pass
        return profile

    def save(self):
        self.profile["chips"] = self.chips
        self.profile["starting_chips"] = DEFAULT_CHIPS
        try:
            with open(PROFILE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.profile, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def get_bet(self, minimum=1, maximum=None):
        maximum = self.chips if maximum is None else min(maximum, self.chips)
        return clamp_int(self.bet_input, minimum, max(minimum, maximum), min(100, max(minimum, maximum)))

    def set_bet(self, value):
        self.bet_input = str(max(1, min(MAX_CHIPS, int(value))))

    def change_bet(self, delta):
        self.set_bet(clamp_int(self.bet_input, 1, MAX_CHIPS, 100) + delta)

    def visit(self, game_id):
        visited = self.profile["stats"]["visited_games"]
        if game_id not in visited:
            visited.append(game_id)
        self.achievements.check_common()
        self.save()

    def record(self, game_id, result, net, extra=None):
        extra = extra or {}
        s = self.profile["stats"]
        s["rounds"] += 1
        s["game_rounds"][game_id] += 1
        if result == "win":
            s["wins"] += 1
            s["game_wins"][game_id] += 1
            s["current_streak"] += 1
            s["best_streak"] = max(s["best_streak"], s["current_streak"])
        elif result == "loss":
            s["losses"] += 1
            s["current_streak"] = 0
        else:
            s["ties"] += 1
            s["current_streak"] = 0
        s["biggest_win"] = max(s["biggest_win"], max(0, net))
        s["biggest_balance"] = max(s["biggest_balance"], self.chips)
        self.achievements.check_common()
        if result == "win":
            self.achievements.unlock({
                "holdem": "holdem_win",
                "baccarat": "baccarat_win",
                "zjh": "zjh_win",
                "dice": "dice_win",
            }.get(game_id, "first_win"))
        for achievement_id in extra.get("achievements", []):
            self.achievements.unlock(achievement_id)
        self.save()

    def restart(self):
        if self.chips > 0:
            self.message = "只有输光全部筹码后才能重新开始"
            return
        self.starting_chips = DEFAULT_CHIPS
        self.chips = DEFAULT_CHIPS
        self.current_game = None
        self.scene = "lobby"
        self.active_input = None
        self.message = f"重新开始：获得 ${DEFAULT_CHIPS:,} 虚拟筹码"
        for game in (self.holdem, self.baccarat, self.blackjack, self.zjh, self.dice):
            game.reset()
        self.save()

    def open_game(self, game_id):
        self.scene = game_id
        self.current_game = getattr(self, game_id)
        self.active_input = None
        self.visit(game_id)
        self.current_game.on_enter()

    def return_lobby(self):
        if self.current_game:
            self.current_game.leave()
        self.current_game = None
        self.scene = "lobby"
        self.active_input = None
        self.message = f"当前虚拟筹码 ${self.chips:,}"
        self.save()

    def handle_input(self, event):
        if not self.active_input:
            return False
        attr = self.active_input
        value = getattr(self, attr)
        if event.key == pygame.K_BACKSPACE:
            value = value[:-1]
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.active_input = None
            return True
        elif event.unicode.isdigit() and len(value) < 9:
            if value == "0":
                value = ""
            value += event.unicode
        setattr(self, attr, value)
        return True

    def common_top(self, surface, title, mouse):
        pygame.draw.rect(surface, DARK_RED, (0, 0, VW, 42))
        pygame.draw.rect(surface, GOLD, (0, 40, VW, 2))
        text(surface, title, 14, 11, 16, GOLD, False, True, True)
        text(surface, f"虚拟筹码 ${self.chips:,}", 245, 13, 12, WHITE, False, True)
        button(surface, pygame.Rect(483, 7, 68, 27), "档案", mouse, True, DARK_GOLD, 10)
        button(surface, pygame.Rect(557, 7, 70, 27), "大厅", mouse, True, DARK_GOLD, 10)

    def game_common_click(self, pos):
        if pygame.Rect(483, 7, 68, 27).collidepoint(pos):
            self.profile_return_scene = self.scene
            self.scene = "profile"
            self.active_input = None
            return True
        if pygame.Rect(557, 7, 70, 27).collidepoint(pos):
            self.return_lobby()
            return True
        return False

    def lobby_rects(self):
        return {
            "profile": pygame.Rect(18, 69, 92, 28),
            "balance": pygame.Rect(120, 69, 382, 28),
            "restart": pygame.Rect(512, 69, 110, 28),
            "holdem": pygame.Rect(22, 126, 188, 86),
            "baccarat": pygame.Rect(226, 126, 188, 86),
            "blackjack": pygame.Rect(430, 126, 188, 86),
            "zjh": pygame.Rect(124, 226, 188, 86),
            "dice": pygame.Rect(328, 226, 188, 86),
        }

    def draw_lobby_card(self, surface, rect, title, subtitle, color, icon, mouse):
        hover = rect.collidepoint(mouse)
        fill = tuple(min(255, c + 20) for c in color) if hover else color
        panel(surface, rect, GOLD, fill)
        pygame.draw.rect(surface, (255, 255, 255, 25), (rect.x + 8, rect.y + 8, 48, 48))
        text(surface, icon, rect.x + 32, rect.y + 32, 24, WHITE, True, True)
        text(surface, title, rect.x + 66, rect.y + 15, 15, WHITE, False, True)
        wrapped(surface, subtitle, pygame.Rect(rect.x + 66, rect.y + 39, rect.width - 76, 38), 9, CREAM, 3)

    def draw_lobby(self, mouse):
        CANVAS.fill((18, 19, 29))
        for x in range(0, VW, 16):
            pygame.draw.rect(CANVAS, GOLD if x % 32 == 0 else RED, (x + 4, 8, 5, 5))
        text(CANVAS, "PIXEL CASINO", 320, 28, 23, GOLD, True, True, True)
        text(CANVAS, "五款纯虚拟筹码小游戏", 320, 52, 9, CREAM, True, True)
        r = self.lobby_rects()
        button(CANVAS, r["profile"], "玩家档案", mouse, True, DARK_GOLD, 9)
        panel(CANVAS, r["balance"], GOLD, PANEL_2)
        text(CANVAS, f"当前虚拟筹码  ${self.chips:,}", r["balance"].centerx, r["balance"].centery, 11, WHITE, True, True)
        can_restart = self.chips <= 0
        button(CANVAS, r["restart"], "输光后重开", mouse, can_restart, RED, 9)
        self.draw_lobby_card(CANVAS, r["holdem"], "7人无限注德州", "你与 6 名电脑玩家同桌，含按钮、盲注、边池与多人摊牌。", GREEN, "7H", mouse)
        self.draw_lobby_card(CANVAS, r["baccarat"], "百家乐", "押闲、庄或和；按照标准第三张牌规则结算。", BLUE, "B", mouse)
        self.draw_lobby_card(CANVAS, r["blackjack"], "BLACKJACK", "21 点，支持要牌、停牌、双倍与分牌。", PURPLE, "21", mouse)
        self.draw_lobby_card(CANVAS, r["zjh"], "炸金花", "三张牌比大小，可跟注、加注、比牌或弃牌。", ORANGE, "3", mouse)
        self.draw_lobby_card(CANVAS, r["dice"], "幸运骰子", "三骰大小单双、指定点数和任意围骰。", DARK_RED, "D6", mouse)
        text(CANVAS, self.message, 320, 333, 9, GOLD, True, True)
        notice = "筹码只能通过游戏改变；归零后可固定以 5,000 重新开始"
        text(CANVAS, notice, 320, 351, 8, GRAY, True)

    def draw_profile(self, mouse):
        CANVAS.fill((18, 20, 29))
        pygame.draw.rect(CANVAS, DARK_RED, (0, 0, VW, 48))
        pygame.draw.rect(CANVAS, GOLD, (0, 46, VW, 2))
        text(CANVAS, "玩家档案", 18, 12, 20, GOLD, False, True, True)
        text(CANVAS, "跨游戏统计与成就", 136, 19, 10, CREAM, False, True)
        button(CANVAS, pygame.Rect(554, 9, 72, 27), "返回", mouse, True, DARK_GOLD, 10)
        s = self.profile["stats"]
        level = 1 + s["xp"] // 300
        left = pygame.Rect(16, 60, 198, 284)
        panel(CANVAS, left)
        text(CANVAS, f"赌场等级 {level}", 30, 74, 15, GOLD, False, True)
        text(CANVAS, f"XP {s['xp']}", 30, 97, 10, CREAM, False, True)
        progress = s["xp"] % 300
        pygame.draw.rect(CANVAS, DARK_GRAY, (30, 116, 170, 10))
        pygame.draw.rect(CANVAS, BLUE, (30, 116, int(170 * progress / 300), 10))
        pygame.draw.rect(CANVAS, WHITE, (30, 116, 170, 10), 1)
        stats = [
            ("当前筹码", f"${self.chips:,}"),
            ("总局数", s["rounds"]),
            ("胜 / 负 / 平", f"{s['wins']} / {s['losses']} / {s['ties']}"),
            ("当前连胜", s["current_streak"]),
            ("最高连胜", s["best_streak"]),
            ("最大单局收益", f"${s['biggest_win']:,}"),
            ("最高资产", f"${s['biggest_balance']:,}"),
        ]
        y = 145
        for label, value in stats:
            text(CANVAS, label, 30, y, 9, GRAY, False, True)
            text(CANVAS, value, 188, y, 9, WHITE, True, True)
            y += 20
        y += 4
        names = [("德州", "holdem"), ("百家乐", "baccarat"), ("21点", "blackjack"), ("炸金花", "zjh"), ("骰子", "dice")]
        for label, gid in names:
            text(CANVAS, f"{label} {s['game_wins'][gid]}/{s['game_rounds'][gid]}", 30, y, 8, CREAM)
            y += 15
        right = pygame.Rect(226, 60, 398, 284)
        panel(CANVAS, right)
        text(CANVAS, f"成就 {len(self.profile['unlocked'])}/{len(ACHIEVEMENTS)}", 240, 72, 13, GOLD, False, True)
        text(CANVAS, "滚轮浏览", 566, 75, 8, GRAY, True)
        maximum = max(0, len(ACHIEVEMENTS) - 7)
        self.profile_scroll = max(0, min(maximum, self.profile_scroll))
        visible = ACHIEVEMENTS[self.profile_scroll:self.profile_scroll + 7]
        for row, a in enumerate(visible):
            y = 94 + row * 34
            unlocked = a["id"] in self.profile["unlocked"]
            rr = pygame.Rect(238, y, 350, 30)
            pygame.draw.rect(CANVAS, (41, 46, 60) if unlocked else (31, 32, 41), rr)
            pygame.draw.rect(CANVAS, GOLD if unlocked else DARK_GRAY, rr, 1)
            text(CANVAS, "★" if unlocked else "?", 254, y + 15, 10, GOLD if unlocked else GRAY, True, True)
            text(CANVAS, a["title"], 270, y + 3, 10, WHITE if unlocked else GRAY, False, True)
            text(CANVAS, a["desc"], 270, y + 16, 8, CREAM if unlocked else GRAY)
            text(CANVAS, f"{a['xp']}XP", 563, y + 15, 8, GOLD if unlocked else GRAY, True, True)
        button(CANVAS, pygame.Rect(594, 98, 20, 40), "▲", mouse, self.profile_scroll > 0, DARK_GOLD, 9)
        button(CANVAS, pygame.Rect(594, 292, 20, 40), "▼", mouse, self.profile_scroll < maximum, DARK_GOLD, 9)

    def handle_key(self, event):
        if self.handle_input(event):
            return
        if self.scene == "profile":
            if event.key == pygame.K_ESCAPE:
                self.scene = self.profile_return_scene
            elif event.key == pygame.K_UP:
                self.profile_scroll -= 1
            elif event.key == pygame.K_DOWN:
                self.profile_scroll += 1
            return
        if self.scene == "lobby":
            keys = {pygame.K_1: "holdem", pygame.K_2: "baccarat", pygame.K_3: "blackjack", pygame.K_4: "zjh", pygame.K_5: "dice"}
            if event.key in keys:
                self.open_game(keys[event.key])
            elif event.key == pygame.K_r and self.chips <= 0:
                self.restart()
            return
        if event.key == pygame.K_ESCAPE:
            self.return_lobby()
        elif self.current_game:
            self.current_game.handle_key(event)

    def handle_click(self, pos):
        if self.scene == "profile":
            if pygame.Rect(554, 9, 72, 27).collidepoint(pos):
                self.scene = self.profile_return_scene
            elif pygame.Rect(594, 98, 20, 40).collidepoint(pos):
                self.profile_scroll -= 1
            elif pygame.Rect(594, 292, 20, 40).collidepoint(pos):
                self.profile_scroll += 1
            return
        if self.scene == "lobby":
            r = self.lobby_rects()
            if r["restart"].collidepoint(pos):
                self.restart()
            elif r["profile"].collidepoint(pos):
                self.profile_return_scene = "lobby"
                self.scene = "profile"
            else:
                for gid in ["holdem", "baccarat", "blackjack", "zjh", "dice"]:
                    if r[gid].collidepoint(pos):
                        self.open_game(gid)
                        break
            return
        if self.game_common_click(pos):
            return
        if self.current_game:
            self.current_game.handle_click(pos)

    def update(self):
        self.achievements.update()
        if self.current_game and self.scene not in ("lobby", "profile"):
            self.current_game.update()

    def draw(self, mouse):
        if self.scene == "lobby":
            self.draw_lobby(mouse)
        elif self.scene == "profile":
            self.draw_profile(mouse)
        else:
            self.current_game.draw(mouse)
        self.achievements.draw(CANVAS)


class BaseGame:
    def __init__(self, app):
        self.app = app
        self.message = ""

    def reset(self):
        pass

    def on_enter(self):
        pass

    def leave(self):
        pass

    def update(self):
        pass

    def handle_key(self, event):
        pass

    def handle_click(self, pos):
        pass


class HoldemGame(BaseGame):
    SEAT_NAMES = ["你", "MAYA", "LEO", "NOVA", "ACE", "LUNA", "MAX"]
    SEAT_PANELS = {
        0: pygame.Rect(350, 238, 114, 38),
        1: pygame.Rect(64, 225, 102, 38),
        2: pygame.Rect(24, 132, 102, 38),
        3: pygame.Rect(126, 68, 102, 38),
        4: pygame.Rect(269, 55, 102, 38),
        5: pygame.Rect(412, 68, 102, 38),
        6: pygame.Rect(514, 132, 102, 38),
    }
    SEAT_CARDS = {
        0: (266, 218),
        1: (83, 190),
        2: (48, 96),
        3: (150, 108),
        4: (293, 96),
        5: (436, 108),
        6: (538, 96),
    }

    def __init__(self, app):
        super().__init__(app)
        self.table = None
        self.raise_input = ""
        self.bot_stacks = [DEFAULT_CHIPS] * 6
        self.reset()

    @property
    def player_stack(self):
        return self.app.chips

    @player_stack.setter
    def player_stack(self, value):
        self.app.chips = max(0, int(value))
        if self.seats:
            self.seats[0]["stack"] = self.app.chips

    @property
    def sb(self):
        return self.table["sb"] if self.table else 0

    @property
    def bb(self):
        return self.table["bb"] if self.table else 0

    def reset(self):
        self.table = None
        self.deck = []
        self.community = []
        self.seats = []
        self.street = 0
        self.pot = 0
        self.current_bet = 0
        self.last_full_raise = 0
        self.pending = set()
        self.acted_since_full_raise = set()
        self.actor = None
        self.button_seat = 6
        self.small_blind_seat = None
        self.big_blind_seat = None
        self.hand_over = True
        self.reveal = False
        self.bot_time = 0
        self.hand_allin = False
        self.hand_start_stack = self.player_stack
        self.showdown_scores = {}
        self.message = "选择 7 人德州扑克场次"
        self.bot_stacks = [DEFAULT_CHIPS] * 6

    def on_enter(self):
        if self.table is None:
            self.message = "选择 7 人德州扑克场次"

    def leave(self):
        if self.table and not self.hand_over:
            self.force_leave_hand()
        self.table = None
        self.hand_over = True

    def force_leave_hand(self):
        if not self.seats:
            return
        if not self.seats[0]["folded"]:
            self.seats[0]["folded"] = True
        live_bots = [i for i in range(1, 7) if not self.seats[i]["folded"]]
        winner = live_bots[0] if live_bots else 1
        self.set_stack(winner, self.stack(winner) + self.pot)
        self.hand_over = True
        self.actor = None
        self.message = "你离开牌桌，本局按弃牌处理"
        self.finish_record()

    def enter_table(self, index):
        table = HOLDEM_TABLES[index]
        if self.player_stack < table["bb"]:
            self.message = "筹码不足一个大盲，请选择更低场次"
            return
        self.table = table
        base = max(DEFAULT_CHIPS, table["bb"] * 100)
        self.bot_stacks = [base for _ in range(6)]
        self.button_seat = 6
        self.start_hand()

    def make_seat(self, index, stack):
        return {
            "name": self.SEAT_NAMES[index],
            "stack": int(stack),
            "cards": [],
            "folded": False,
            "all_in": False,
            "street_bet": 0,
            "total_bet": 0,
            "last_action": "",
        }

    def stack(self, seat):
        if seat == 0:
            return self.app.chips
        return self.seats[seat]["stack"]

    def set_stack(self, seat, value):
        value = max(0, int(value))
        self.seats[seat]["stack"] = value
        if seat == 0:
            self.app.chips = value

    def next_seat(self, seat, condition=None):
        for step in range(1, 8):
            candidate = (seat + step) % 7
            if condition is None or condition(candidate):
                return candidate
        return None

    def in_hand(self, seat):
        return not self.seats[seat]["folded"]

    def can_act(self, seat):
        return self.in_hand(seat) and not self.seats[seat]["all_in"] and self.stack(seat) > 0

    def live_seats(self):
        return [i for i in range(7) if self.in_hand(i)]

    def active_seats(self):
        return [i for i in range(7) if self.can_act(i)]

    def amount_to_call(self, seat):
        return max(0, self.current_bet - self.seats[seat]["street_bet"])

    def start_hand(self):
        if not self.table:
            return
        if self.player_stack < self.bb:
            self.hand_over = True
            self.actor = None
            if self.player_stack == 0:
                self.message = "筹码已经输光，请返回大厅重新开始"
            else:
                self.message = "筹码不足本场大盲，请返回选择更低场次"
            return

        base = max(DEFAULT_CHIPS, self.bb * 100)
        for i in range(6):
            if self.bot_stacks[i] < self.bb:
                self.bot_stacks[i] = base

        stacks = [self.player_stack] + self.bot_stacks[:]
        self.seats = [self.make_seat(i, stacks[i]) for i in range(7)]
        self.button_seat = self.next_seat(self.button_seat, lambda i: self.stack(i) > 0)
        self.small_blind_seat = self.next_seat(self.button_seat, lambda i: self.stack(i) > 0)
        self.big_blind_seat = self.next_seat(self.small_blind_seat, lambda i: self.stack(i) > 0)

        self.deck = make_deck()
        for _ in range(2):
            for seat in range(7):
                self.seats[seat]["cards"].append(self.deck.pop())

        self.community = []
        self.street = 0
        self.pot = 0
        self.current_bet = 0
        self.last_full_raise = self.bb
        self.pending = set()
        self.acted_since_full_raise = set()
        self.hand_over = False
        self.reveal = False
        self.hand_allin = False
        self.showdown_scores = {}
        self.hand_start_stack = self.player_stack

        self.post_blind(self.small_blind_seat, self.sb, "小盲")
        self.post_blind(self.big_blind_seat, self.bb, "大盲")
        self.current_bet = max(seat["street_bet"] for seat in self.seats)
        self.pending = set(self.active_seats())
        self.actor = self.next_seat(self.big_blind_seat, lambda i: i in self.pending)
        self.message = f"按钮位：{self.SEAT_NAMES[self.button_seat]} · 翻牌前行动开始"
        self.prepare_actor()

    def post_blind(self, seat, amount, label):
        paid = self.put_chips(seat, amount)
        self.seats[seat]["last_action"] = f"{label} {paid}"

    def put_chips(self, seat, amount):
        paid = min(max(0, int(amount)), self.stack(seat))
        self.set_stack(seat, self.stack(seat) - paid)
        self.seats[seat]["street_bet"] += paid
        self.seats[seat]["total_bet"] += paid
        self.pot += paid
        if self.stack(seat) == 0:
            self.seats[seat]["all_in"] = True
            if seat == 0:
                self.hand_allin = True
        return paid

    def put_to(self, seat, target):
        delta = max(0, int(target) - self.seats[seat]["street_bet"])
        return self.put_chips(seat, delta)

    def opponents_can_respond(self, seat):
        return any(i != seat and self.can_act(i) for i in range(7))

    def legal_bounds(self, seat):
        if self.hand_over or not self.can_act(seat):
            return None
        if not self.opponents_can_respond(seat):
            return None
        maximum = self.seats[seat]["street_bet"] + self.stack(seat)
        if maximum <= self.current_bet:
            return None
        if seat in self.acted_since_full_raise:
            return None
        minimum = self.bb if self.current_bet == 0 else self.current_bet + self.last_full_raise
        return minimum, maximum

    def default_raise(self):
        if self.actor != 0 or self.hand_over:
            return
        bounds = self.legal_bounds(0)
        if bounds:
            minimum, maximum = bounds
            self.raise_input = str(min(minimum, maximum))

    def check_call(self, seat):
        if seat != self.actor or not self.can_act(seat):
            return
        needed = self.amount_to_call(seat)
        paid = self.put_to(seat, self.seats[seat]["street_bet"] + needed)
        self.pending.discard(seat)
        self.acted_since_full_raise.add(seat)
        if needed == 0:
            action = "过牌"
        elif self.seats[seat]["all_in"]:
            action = f"跟注全下 {paid}"
        else:
            action = f"跟注 {paid}"
        self.seats[seat]["last_action"] = action
        self.message = f"{self.SEAT_NAMES[seat]} {action}"
        self.after_action(seat)

    def raise_to(self, seat, target):
        if seat != self.actor or not self.can_act(seat):
            return
        bounds = self.legal_bounds(seat)
        if not bounds:
            self.message = "当前行动没有合法加注选项"
            return
        minimum, maximum = bounds
        target = min(int(target), maximum)
        if target <= self.current_bet:
            self.message = f"至少需要跟到 ${self.current_bet}"
            return
        full_raise = target >= minimum
        if not full_raise and target != maximum:
            self.message = f"最小加注到 ${minimum}，不足时只能全下到 ${maximum}"
            return

        old_bet = self.current_bet
        self.put_to(seat, target)
        actual = self.seats[seat]["street_bet"]
        raise_size = actual - old_bet
        self.current_bet = actual
        if full_raise:
            self.last_full_raise = raise_size
            self.acted_since_full_raise = {seat}
            self.pending = {i for i in range(7) if i != seat and self.can_act(i)}
        else:
            self.acted_since_full_raise.add(seat)
            self.pending.discard(seat)
            for i in range(7):
                if i != seat and self.can_act(i):
                    if self.seats[i]["street_bet"] < self.current_bet or i not in self.acted_since_full_raise:
                        self.pending.add(i)

        action = f"全下到 {actual}" if self.seats[seat]["all_in"] else f"加注到 {actual}"
        self.seats[seat]["last_action"] = action
        self.message = f"{self.SEAT_NAMES[seat]} {action}"
        self.after_action(seat)

    def fold(self, seat):
        if seat != self.actor or not self.can_act(seat):
            return
        self.seats[seat]["folded"] = True
        self.seats[seat]["last_action"] = "弃牌"
        self.pending.discard(seat)
        self.acted_since_full_raise.add(seat)
        self.message = f"{self.SEAT_NAMES[seat]} 弃牌"
        self.after_action(seat)

    def after_action(self, seat):
        if len(self.live_seats()) == 1:
            self.award_uncontested(self.live_seats()[0])
            return

        self.pending = {i for i in self.pending if self.can_act(i)}
        if not self.pending:
            if len(self.active_seats()) < 2:
                self.runout_board()
            else:
                self.end_betting_round()
            return

        self.actor = self.next_seat(seat, lambda i: i in self.pending)
        self.prepare_actor()

    def end_betting_round(self):
        if self.street == 3:
            self.showdown()
            return
        if self.street == 0:
            self.community.extend([self.deck.pop(), self.deck.pop(), self.deck.pop()])
        else:
            self.community.append(self.deck.pop())
        self.street += 1
        for seat in self.seats:
            seat["street_bet"] = 0
            if seat["last_action"] not in ("弃牌",):
                seat["last_action"] = ""
        self.current_bet = 0
        self.last_full_raise = self.bb
        self.acted_since_full_raise = set()
        self.pending = set(self.active_seats())
        street_name = ["翻牌前", "翻牌圈", "转牌圈", "河牌圈"][self.street]
        self.message = f"进入{street_name}"
        if len(self.active_seats()) < 2:
            self.runout_board()
            return
        self.actor = self.next_seat(self.button_seat, lambda i: i in self.pending)
        self.prepare_actor()

    def runout_board(self):
        while len(self.community) < 5:
            self.community.append(self.deck.pop())
        self.street = 3
        self.showdown()

    def award_uncontested(self, winner):
        amount = self.pot
        self.set_stack(winner, self.stack(winner) + amount)
        self.hand_over = True
        self.actor = None
        self.reveal = False
        self.message = f"其余玩家全部弃牌，{self.SEAT_NAMES[winner]} 赢得 ${amount:,}"
        self.finish_record()

    def side_pots(self):
        levels = sorted({seat["total_bet"] for seat in self.seats if seat["total_bet"] > 0})
        pots = []
        previous = 0
        for level in levels:
            contributors = [i for i in range(7) if self.seats[i]["total_bet"] >= level]
            amount = (level - previous) * len(contributors)
            eligible = [i for i in contributors if not self.seats[i]["folded"]]
            if amount > 0 and eligible:
                pots.append((amount, eligible))
            previous = level
        return pots

    def winner_order(self, winners):
        ordered = []
        current = self.button_seat
        for _ in range(7):
            current = (current + 1) % 7
            if current in winners:
                ordered.append(current)
        return ordered

    def showdown(self):
        self.hand_over = True
        self.actor = None
        self.reveal = True
        self.showdown_scores = {
            i: best_hand(self.seats[i]["cards"] + self.community)
            for i in self.live_seats()
        }
        won_by = {i: 0 for i in range(7)}
        for amount, eligible in self.side_pots():
            best_score = max(self.showdown_scores[i] for i in eligible)
            winners = [i for i in eligible if self.showdown_scores[i] == best_score]
            share, remainder = divmod(amount, len(winners))
            for winner in winners:
                won_by[winner] += share
            for winner in self.winner_order(winners)[:remainder]:
                won_by[winner] += 1
        for seat, amount in won_by.items():
            if amount:
                self.set_stack(seat, self.stack(seat) + amount)

        top_winners = [i for i, amount in won_by.items() if amount == max(won_by.values()) and amount > 0]
        if len(top_winners) == 1:
            winner = top_winners[0]
            score = self.showdown_scores.get(winner)
            self.message = f"{self.SEAT_NAMES[winner]} 用{holdem_name(score)}赢得最多筹码 ${won_by[winner]:,}"
        else:
            names = "、".join(self.SEAT_NAMES[i] for i in top_winners)
            self.message = f"{names} 平分主要底池"
        self.finish_record()

    def finish_record(self):
        for i in range(1, 7):
            self.bot_stacks[i - 1] = self.stack(i)
        net = self.player_stack - self.hand_start_stack
        result = "win" if net > 0 else "loss" if net < 0 else "tie"
        extra = []
        if result == "win":
            if self.hand_allin:
                extra.append("holdem_allin")
            if 0 in self.showdown_scores and self.showdown_scores[0][0] >= 5:
                extra.append("holdem_flush")
        self.app.record("holdem", result, net, {"achievements": extra})
        if self.player_stack == 0:
            self.message += " · 你的筹码已归零，可返回大厅重新开始"

    def preflop_strength(self, cards):
        (r1, s1), (r2, s2) = cards
        a, b = RANK_VALUE[r1], RANK_VALUE[r2]
        high, low = max(a, b), min(a, b)
        value = (high + low) / 30
        if a == b:
            value += 0.28 + high / 60
        if s1 == s2:
            value += 0.07
        gap = abs(a - b)
        if gap == 1:
            value += 0.07
        elif gap == 2:
            value += 0.03
        if high >= 12:
            value += 0.08
        return max(0.05, min(0.98, value))

    def bot_strength(self, seat):
        if self.street == 0:
            strength = self.preflop_strength(self.seats[seat]["cards"])
        else:
            strength = estimate_equity(self.seats[seat]["cards"], self.community, 26)
        opponents = max(1, len(self.live_seats()) - 1)
        return max(0.01, min(0.99, strength ** (1 + 0.12 * (opponents - 1))))

    def schedule_bot(self):
        self.bot_time = pygame.time.get_ticks() + random.randint(350, 700)

    def prepare_actor(self):
        if self.actor is None:
            return
        if self.actor == 0:
            self.default_raise()
            self.message += " · 轮到你"
        else:
            self.schedule_bot()

    def bot_action(self):
        seat = self.actor
        if seat is None or seat == 0 or self.hand_over or not self.can_act(seat):
            return
        strength = self.bot_strength(seat)
        to_call = self.amount_to_call(seat)
        pot_odds = to_call / max(1, self.pot + to_call)
        bounds = self.legal_bounds(seat)
        pressure = to_call / max(1, self.stack(seat) + to_call)

        if to_call > 0 and strength + random.uniform(-0.08, 0.08) < pot_odds + pressure * 0.22:
            self.fold(seat)
            return

        raise_threshold = 0.70 if to_call else 0.58
        bluff = random.random() < (0.035 if len(self.live_seats()) > 3 else 0.07)
        if bounds and (strength > raise_threshold or bluff) and random.random() < 0.58:
            minimum, maximum = bounds
            if strength > 0.88 and random.random() < 0.22:
                target = maximum
            else:
                desired = self.current_bet + max(self.last_full_raise, int(max(self.bb, self.pot) * random.uniform(0.35, 0.75)))
                target = max(minimum, min(maximum, desired))
            self.raise_to(seat, target)
        else:
            self.check_call(seat)

    def update(self):
        if self.actor not in (None, 0) and pygame.time.get_ticks() >= self.bot_time:
            self.bot_action()

    def handle_key(self, event):
        if self.table is None:
            if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.enter_table(event.key - pygame.K_1)
            return
        if self.app.active_input == "holdem_raise":
            return
        if event.key in (pygame.K_c, pygame.K_SPACE):
            if self.hand_over:
                self.start_hand()
            elif self.actor == 0:
                self.check_call(0)
        elif event.key == pygame.K_r and self.actor == 0:
            self.raise_to(0, clamp_int(self.raise_input, 1, MAX_CHIPS, self.current_bet + self.bb))
        elif event.key == pygame.K_f and self.actor == 0:
            self.fold(0)
        elif event.key == pygame.K_a and self.actor == 0:
            bounds = self.legal_bounds(0)
            if bounds:
                self.hand_allin = True
                self.raise_to(0, bounds[1])
            else:
                self.check_call(0)

    def handle_click(self, pos):
        if self.table is None:
            for i in range(3):
                rect = pygame.Rect(86, 112 + i * 65, 468, 48)
                if rect.collidepoint(pos):
                    self.enter_table(i)
            return
        if pygame.Rect(302, 294, 88, 26).collidepoint(pos):
            self.app.active_input = "holdem_raise"
            return
        if pygame.Rect(396, 294, 48, 26).collidepoint(pos):
            self.raise_input = str(max(1, clamp_int(self.raise_input, 1, MAX_CHIPS, self.bb) - self.bb))
        elif pygame.Rect(448, 294, 48, 26).collidepoint(pos):
            self.raise_input = str(clamp_int(self.raise_input, 1, MAX_CHIPS, self.bb) + self.bb)
        elif pygame.Rect(500, 294, 58, 26).collidepoint(pos):
            bounds = self.legal_bounds(0)
            if bounds:
                self.raise_input = str(bounds[1])
        elif pygame.Rect(278, 328, 82, 25).collidepoint(pos):
            if self.hand_over:
                self.start_hand()
            elif self.actor == 0:
                self.check_call(0)
        elif pygame.Rect(365, 328, 82, 25).collidepoint(pos) and self.actor == 0:
            self.raise_to(0, clamp_int(self.raise_input, 1, MAX_CHIPS, self.current_bet + self.bb))
        elif pygame.Rect(452, 328, 65, 25).collidepoint(pos) and self.actor == 0:
            self.fold(0)
        elif pygame.Rect(522, 328, 82, 25).collidepoint(pos) and self.actor == 0:
            bounds = self.legal_bounds(0)
            if bounds:
                self.hand_allin = True
                self.raise_to(0, bounds[1])
            else:
                self.check_call(0)

    def draw_mini_card(self, card, x, y, hidden=True):
        rect = pygame.Rect(x, y, 22, 30)
        pygame.draw.rect(CANVAS, BLACK, rect.move(2, 2))
        if hidden:
            pygame.draw.rect(CANVAS, DARK_RED, rect)
            pygame.draw.rect(CANVAS, CREAM, rect, 1)
            pygame.draw.rect(CANVAS, RED, (x + 3, y + 3, 16, 24))
            pygame.draw.rect(CANVAS, GOLD, (x + 7, y + 7, 3, 3))
            pygame.draw.rect(CANVAS, GOLD, (x + 13, y + 14, 3, 3))
            pygame.draw.rect(CANVAS, GOLD, (x + 7, y + 21, 3, 3))
        else:
            rank, suit = card
            color = RED if suit in ("H", "D") else BLACK
            pygame.draw.rect(CANVAS, CREAM, rect)
            pygame.draw.rect(CANVAS, BLACK, rect, 1)
            text(CANVAS, rank, x + 3, y + 2, 7, color, False, True)
            text(CANVAS, {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}[suit], x + 11, y + 19, 8, color, True, True)

    def draw_seat(self, seat):
        data = self.seats[seat]
        rect = self.SEAT_PANELS[seat]
        if data["folded"]:
            fill = (42, 42, 49)
            border = GRAY
        elif self.actor == seat and not self.hand_over:
            fill = (54, 61, 73)
            border = GOLD
        elif data["all_in"]:
            fill = (74, 31, 43)
            border = LIGHT_RED
        else:
            fill = PANEL_2
            border = CREAM
        panel(CANVAS, rect, border, fill)
        name = data["name"]
        if seat == self.button_seat:
            name += "  D"
        text(CANVAS, name, rect.x + 6, rect.y + 4, 8, GOLD if seat == self.button_seat else WHITE, False, True)
        text(CANVAS, f"${self.stack(seat):,}", rect.right - 27, rect.y + 9, 7, CREAM, True, True)
        action = data["last_action"] or ("已弃牌" if data["folded"] else "等待")
        text(CANVAS, action, rect.centerx, rect.y + 26, 7, LIGHT_RED if data["all_in"] else GRAY, True, True)

        card_x, card_y = self.SEAT_CARDS[seat]
        if seat == 0:
            for i, card in enumerate(data["cards"]):
                draw_card(CANVAS, card, card_x + i * 44, card_y, small=True)
        else:
            show = self.reveal and not data["folded"]
            for i, card in enumerate(data["cards"]):
                self.draw_mini_card(card, card_x + i * 25, card_y, not show)

    def draw(self, mouse):
        CANVAS.fill((18, 20, 27))
        self.app.common_top(CANVAS, "7人无限注德州扑克", mouse)
        if self.table is None:
            text(CANVAS, "选择 7 人现金桌场次", 320, 76, 16, GOLD, True, True)
            for i, table in enumerate(HOLDEM_TABLES):
                rect = pygame.Rect(86, 112 + i * 65, 468, 48)
                panel(CANVAS, rect, GOLD, table["color"])
                text(CANVAS, str(i + 1), rect.x + 28, rect.centery, 14, GOLD, True, True)
                text(CANVAS, table["name"], rect.x + 62, rect.y + 7, 12, WHITE, False, True)
                text(CANVAS, f"7人桌 · 小盲 ${table['sb']} · 大盲 ${table['bb']}", rect.x + 62, rect.y + 27, 8, CREAM)
            text(CANVAS, self.message, 320, 323, 9, GOLD, True)
            return

        text(CANVAS, f"{self.table['name']} · 7人桌 · 底池 ${self.pot:,}", 165, 47, 9, CREAM)
        pygame.draw.ellipse(CANVAS, BLACK, (16, 53, 608, 232))
        pygame.draw.ellipse(CANVAS, DARK_GOLD, (21, 57, 598, 224))
        pygame.draw.ellipse(CANVAS, DARK_GREEN, (29, 64, 582, 210))
        pygame.draw.ellipse(CANVAS, GREEN, (36, 70, 568, 198))

        for seat in range(1, 7):
            self.draw_seat(seat)

        for i in range(5):
            x = 185 + i * 54
            if i < len(self.community):
                draw_card(CANVAS, self.community[i], x, 151, small=True)
            else:
                pygame.draw.rect(CANVAS, (25, 86, 57), (x, 151, 38, 54))
                pygame.draw.rect(CANVAS, LIGHT_GREEN, (x, 151, 38, 54), 1)
        text(CANVAS, f"当前下注 ${self.current_bet:,}", 320, 140, 8, CREAM, True, True)

        self.draw_seat(0)

        panel(CANVAS, pygame.Rect(10, 286, 258, 66))
        street_name = ["翻牌前", "翻牌圈", "转牌圈", "河牌圈"][self.street]
        text(CANVAS, street_name, 20, 292, 9, GOLD, False, True)
        wrapped(CANVAS, self.message, pygame.Rect(20, 307, 236, 39), 8, WHITE, 3)

        player_turn = not self.hand_over and self.actor == 0
        input_box(CANVAS, pygame.Rect(302, 294, 88, 26), self.raise_input, self.app.active_input == "holdem_raise", "加注到")
        button(CANVAS, pygame.Rect(396, 294, 48, 26), "-", mouse, player_turn, DARK_GOLD, 12)
        button(CANVAS, pygame.Rect(448, 294, 48, 26), "+", mouse, player_turn, BLUE, 12)
        button(CANVAS, pygame.Rect(500, 294, 58, 26), "最大", mouse, player_turn, RED, 8)
        to_call = self.amount_to_call(0) if player_turn else 0
        call_label = "下一局" if self.hand_over else (f"跟注 {min(to_call, self.player_stack)}" if to_call else "过牌")
        button(CANVAS, pygame.Rect(278, 328, 82, 25), call_label, mouse, self.hand_over or player_turn, BLUE, 8)
        button(CANVAS, pygame.Rect(365, 328, 82, 25), "下注/加注", mouse, player_turn and self.legal_bounds(0) is not None, RED, 8)
        button(CANVAS, pygame.Rect(452, 328, 65, 25), "弃牌", mouse, player_turn, GRAY, 8)
        button(CANVAS, pygame.Rect(522, 328, 82, 25), "全下", mouse, player_turn, DARK_RED, 8)

class BaccaratGame(BaseGame):
    def reset(self):
        self.bet_type = "player"
        self.player_cards = []
        self.banker_cards = []
        self.result = None
        self.history = []
        self.message = "选择闲、庄或和，然后发牌"

    def __init__(self, app):
        super().__init__(app)
        self.reset()

    def on_enter(self):
        self.app.bet_input = str(min(max(100, self.app.get_bet()), max(1, self.app.chips)))

    def leave(self):
        pass

    def baccarat_value(self, card):
        rank = card[0]
        if rank == "A":
            return 1
        if rank in ("10", "J", "Q", "K"):
            return 0
        return int(rank)

    def total(self, cards):
        return sum(self.baccarat_value(c) for c in cards) % 10

    def deal(self):
        bet = self.app.get_bet(1)
        if self.app.chips < bet:
            self.message = "筹码不足"
            return
        self.app.chips -= bet
        deck = make_deck(8)
        self.player_cards = [deck.pop(), deck.pop()]
        self.banker_cards = [deck.pop(), deck.pop()]
        p = self.total(self.player_cards)
        b = self.total(self.banker_cards)
        player_third = None
        if p < 8 and b < 8:
            if p <= 5:
                player_third = deck.pop()
                self.player_cards.append(player_third)
            draw_banker = False
            if player_third is None:
                draw_banker = b <= 5
            else:
                t = self.baccarat_value(player_third)
                draw_banker = (
                    b <= 2 or
                    (b == 3 and t != 8) or
                    (b == 4 and 2 <= t <= 7) or
                    (b == 5 and 4 <= t <= 7) or
                    (b == 6 and 6 <= t <= 7)
                )
            if draw_banker:
                self.banker_cards.append(deck.pop())
        p = self.total(self.player_cards)
        b = self.total(self.banker_cards)
        self.result = "player" if p > b else "banker" if b > p else "tie"
        self.history.insert(0, self.result)
        self.history = self.history[:10]
        payout = 0
        net = -bet
        outcome = "loss"
        extra = []
        if self.result == "tie":
            if self.bet_type == "tie":
                payout = bet * 9
                outcome = "win"
                extra.append("baccarat_tie")
            else:
                payout = bet
                outcome = "tie"
                net = 0
        elif self.bet_type == self.result:
            payout = bet * 2 if self.result == "player" else bet + int(bet * 0.95)
            outcome = "win"
        if payout:
            self.app.chips += payout
            net = payout - bet
        self.message = f"闲 {p} 点 · 庄 {b} 点 · " + ({"player": "闲赢", "banker": "庄赢", "tie": "和局"}[self.result])
        self.app.record("baccarat", outcome, net, {"achievements": extra})

    def handle_key(self, event):
        if event.key == pygame.K_1:
            self.bet_type = "player"
        elif event.key == pygame.K_2:
            self.bet_type = "banker"
        elif event.key == pygame.K_3:
            self.bet_type = "tie"
        elif event.key == pygame.K_SPACE:
            self.deal()

    def handle_click(self, pos):
        if pygame.Rect(40, 260, 100, 32).collidepoint(pos):
            self.bet_type = "player"
        elif pygame.Rect(148, 260, 100, 32).collidepoint(pos):
            self.bet_type = "banker"
        elif pygame.Rect(256, 260, 100, 32).collidepoint(pos):
            self.bet_type = "tie"
        elif pygame.Rect(380, 260, 82, 28).collidepoint(pos):
            self.app.active_input = "bet_input"
        elif pygame.Rect(468, 260, 52, 28).collidepoint(pos):
            self.app.change_bet(-100)
        elif pygame.Rect(526, 260, 52, 28).collidepoint(pos):
            self.app.change_bet(100)
        elif pygame.Rect(452, 302, 126, 35).collidepoint(pos):
            self.deal()

    def draw(self, mouse):
        CANVAS.fill((16, 24, 31))
        self.app.common_top(CANVAS, "百家乐", mouse)
        pygame.draw.ellipse(CANVAS, BLACK, (40, 60, 560, 185))
        pygame.draw.ellipse(CANVAS, DARK_GOLD, (45, 64, 550, 177))
        pygame.draw.ellipse(CANVAS, (18, 72, 83), (52, 71, 536, 163))
        draw_dealer(CANVAS, 320, 78)
        text(CANVAS, "闲家", 160, 112, 13, LIGHT_BLUE, True, True)
        text(CANVAS, "庄家", 480, 112, 13, LIGHT_RED, True, True)
        for i, card in enumerate(self.player_cards):
            draw_card(CANVAS, card, 100 + i * 52, 132, small=True)
        for i, card in enumerate(self.banker_cards):
            draw_card(CANVAS, card, 420 + i * 52, 132, small=True)
        if self.player_cards:
            text(CANVAS, f"{self.total(self.player_cards)} 点", 160, 210, 12, WHITE, True, True)
            text(CANVAS, f"{self.total(self.banker_cards)} 点", 480, 210, 12, WHITE, True, True)
        for label, key, x, color in [("押闲 1:1", "player", 40, BLUE), ("押庄 0.95:1", "banker", 148, RED), ("押和 8:1", "tie", 256, PURPLE)]:
            button(CANVAS, pygame.Rect(x, 260, 100, 32), label, mouse, True, GOLD if self.bet_type == key else color, 9)
        input_box(CANVAS, pygame.Rect(380, 260, 82, 28), self.app.bet_input, self.app.active_input == "bet_input", "下注")
        button(CANVAS, pygame.Rect(468, 260, 52, 28), "-100", mouse, True, DARK_GOLD, 8)
        button(CANVAS, pygame.Rect(526, 260, 52, 28), "+100", mouse, True, BLUE, 8)
        panel(CANVAS, pygame.Rect(40, 302, 390, 35))
        text(CANVAS, self.message, 235, 319, 10, GOLD, True, True)
        button(CANVAS, pygame.Rect(452, 302, 126, 35), "发牌", mouse, self.app.chips > 0, GREEN, 13)
        text(CANVAS, "历史", 45, 346, 8, GRAY)
        colors = {"player": BLUE, "banker": RED, "tie": PURPLE}
        names = {"player": "闲", "banker": "庄", "tie": "和"}
        for i, result in enumerate(self.history):
            pygame.draw.circle(CANVAS, colors[result], (85 + i * 27, 349), 9)
            text(CANVAS, names[result], 85 + i * 27, 349, 7, WHITE, True, True)


class BlackjackGame(BaseGame):
    def __init__(self, app):
        super().__init__(app)
        self.reset()

    def reset(self):
        self.deck = []
        self.dealer = []
        self.hands = []
        self.bets = []
        self.done = []
        self.doubled = []
        self.active = 0
        self.playing = False
        self.reveal = False
        self.from_split = False
        self.message = "设置下注后开始"

    def on_enter(self):
        self.app.bet_input = str(min(max(100, self.app.get_bet()), max(1, self.app.chips)))

    def leave(self):
        if self.playing:
            self.playing = False
            self.hands = []

    def start(self):
        bet = self.app.get_bet(1)
        if self.app.chips < bet:
            self.message = "筹码不足"
            return
        self.app.chips -= bet
        self.deck = make_deck(6)
        self.dealer = [self.deck.pop(), self.deck.pop()]
        self.hands = [[self.deck.pop(), self.deck.pop()]]
        self.bets = [bet]
        self.done = [False]
        self.doubled = [False]
        self.active = 0
        self.playing = True
        self.reveal = False
        self.from_split = False
        p_nat = bj_natural(self.hands[0])
        d_nat = bj_natural(self.dealer)
        if p_nat or d_nat:
            self.reveal = True
            if p_nat and d_nat:
                self.app.chips += bet
                self.message = "双方 Blackjack，退回下注"
                self.app.record("blackjack", "tie", 0)
            elif p_nat:
                payout = bet + int(bet * 1.5)
                self.app.chips += payout
                self.message = f"天然 Blackjack！赢得 ${payout - bet}"
                self.app.record("blackjack", "win", payout - bet, {"achievements": ["blackjack_natural"]})
            else:
                self.message = "荷官 Blackjack"
                self.app.record("blackjack", "loss", -bet)
            self.playing = False
        else:
            self.message = "选择要牌、停牌、双倍或分牌"

    def current_hand(self):
        return self.hands[self.active]

    def advance(self):
        while self.active < len(self.hands) and self.done[self.active]:
            self.active += 1
        if self.active >= len(self.hands):
            self.finish()

    def hit(self):
        if not self.playing:
            self.start()
            return
        hand = self.current_hand()
        hand.append(self.deck.pop())
        total, _ = bj_total(hand)
        if total >= 21:
            self.done[self.active] = True
            self.active += 1
            self.advance()
        else:
            self.message = f"当前 {total} 点"

    def stand(self):
        if not self.playing:
            return
        self.done[self.active] = True
        self.active += 1
        self.advance()

    def double(self):
        if not self.playing or len(self.current_hand()) != 2:
            return
        bet = self.bets[self.active]
        if self.app.chips < bet:
            self.message = "筹码不足以双倍"
            return
        self.app.chips -= bet
        self.bets[self.active] += bet
        self.doubled[self.active] = True
        self.current_hand().append(self.deck.pop())
        self.done[self.active] = True
        self.active += 1
        self.advance()

    def split(self):
        if not self.playing or len(self.hands) != 1 or len(self.hands[0]) != 2:
            return
        hand = self.hands[0]
        if RANK_VALUE[hand[0][0]] != RANK_VALUE[hand[1][0]]:
            self.message = "只有相同点数才能分牌"
            return
        bet = self.bets[0]
        if self.app.chips < bet:
            self.message = "筹码不足以分牌"
            return
        self.app.chips -= bet
        first, second = hand
        self.hands = [[first, self.deck.pop()], [second, self.deck.pop()]]
        self.bets = [bet, bet]
        self.done = [False, False]
        self.doubled = [False, False]
        self.active = 0
        self.from_split = True
        self.message = "已分成两手牌"

    def finish(self):
        self.reveal = True
        while True:
            total, soft = bj_total(self.dealer)
            if total < 17:
                self.dealer.append(self.deck.pop())
            else:
                break
        dealer_total, _ = bj_total(self.dealer)
        net = 0
        won_any = False
        five_card_win = False
        result_parts = []
        for i, hand in enumerate(self.hands):
            total, _ = bj_total(hand)
            bet = self.bets[i]
            if total > 21:
                result_parts.append(f"第{i + 1}手爆牌")
                net -= bet
            elif dealer_total > 21 or total > dealer_total:
                self.app.chips += bet * 2
                net += bet
                won_any = True
                five_card_win |= len(hand) >= 5
                result_parts.append(f"第{i + 1}手获胜")
            elif total == dealer_total:
                self.app.chips += bet
                result_parts.append(f"第{i + 1}手平局")
            else:
                net -= bet
                result_parts.append(f"第{i + 1}手落败")
        achievements = []
        if self.from_split and won_any:
            achievements.append("blackjack_split")
        if five_card_win:
            achievements.append("blackjack_five")
        result = "win" if net > 0 else "loss" if net < 0 else "tie"
        self.message = "，".join(result_parts)
        self.app.record("blackjack", result, net, {"achievements": achievements})
        self.playing = False

    def handle_key(self, event):
        if event.key == pygame.K_SPACE:
            self.hit()
        elif event.key == pygame.K_s:
            self.stand()
        elif event.key == pygame.K_d:
            self.double()
        elif event.key == pygame.K_p:
            self.split()

    def handle_click(self, pos):
        if pygame.Rect(50, 296, 90, 28).collidepoint(pos):
            self.app.active_input = "bet_input"
        elif pygame.Rect(146, 296, 50, 28).collidepoint(pos):
            self.app.change_bet(-100)
        elif pygame.Rect(202, 296, 50, 28).collidepoint(pos):
            self.app.change_bet(100)
        elif pygame.Rect(270, 296, 76, 32).collidepoint(pos):
            self.hit()
        elif pygame.Rect(352, 296, 76, 32).collidepoint(pos):
            self.stand()
        elif pygame.Rect(434, 296, 76, 32).collidepoint(pos):
            self.double()
        elif pygame.Rect(516, 296, 76, 32).collidepoint(pos):
            self.split()

    def draw(self, mouse):
        CANVAS.fill((18, 18, 29))
        self.app.common_top(CANVAS, "BLACKJACK 21点", mouse)
        pygame.draw.ellipse(CANVAS, BLACK, (32, 54, 576, 226))
        pygame.draw.ellipse(CANVAS, DARK_GOLD, (37, 58, 566, 218))
        pygame.draw.ellipse(CANVAS, (26, 69, 57), (44, 65, 552, 204))
        draw_dealer(CANVAS, 320, 78)
        text(CANVAS, "荷官", 320, 118, 10, CREAM, True, True)
        for i, card in enumerate(self.dealer):
            hidden = i == 1 and self.playing and not self.reveal
            draw_card(CANVAS, card, 272 + i * 50, 126, hidden, small=True)
        if self.dealer:
            visible = [self.dealer[0]] if self.playing and not self.reveal else self.dealer
            text(CANVAS, f"{bj_total(visible)[0]} 点" + (" + ?" if self.playing and not self.reveal else ""), 390, 153, 9, WHITE, True)
        if not self.hands:
            text(CANVAS, "点击要牌按钮开始新局", 320, 225, 12, GOLD, True, True)
        else:
            hand_count = len(self.hands)
            for hi, hand in enumerate(self.hands):
                base_x = 195 if hand_count == 1 else 95 + hi * 250
                for i, card in enumerate(hand):
                    draw_card(CANVAS, card, base_x + i * 43, 202, small=True, selected=self.playing and hi == self.active)
                total, _ = bj_total(hand)
                text(CANVAS, f"第{hi + 1}手 · {total}点 · 注${self.bets[hi]}", base_x + 80, 269, 9, GOLD if self.playing and hi == self.active else CREAM, True, True)
        input_box(CANVAS, pygame.Rect(50, 296, 90, 28), self.app.bet_input, self.app.active_input == "bet_input", "下注")
        button(CANVAS, pygame.Rect(146, 296, 50, 28), "-100", mouse, True, DARK_GOLD, 8)
        button(CANVAS, pygame.Rect(202, 296, 50, 28), "+100", mouse, True, BLUE, 8)
        button(CANVAS, pygame.Rect(270, 296, 76, 32), "要牌/开始", mouse, True, BLUE, 9)
        button(CANVAS, pygame.Rect(352, 296, 76, 32), "停牌", mouse, self.playing, GRAY, 10)
        can_double = self.playing and len(self.current_hand()) == 2 and self.app.chips >= self.bets[self.active]
        can_split = self.playing and len(self.hands) == 1 and len(self.hands[0]) == 2 and RANK_VALUE[self.hands[0][0][0]] == RANK_VALUE[self.hands[0][1][0]] and self.app.chips >= self.bets[0]
        button(CANVAS, pygame.Rect(434, 296, 76, 32), "双倍", mouse, can_double, RED, 10)
        button(CANVAS, pygame.Rect(516, 296, 76, 32), "分牌", mouse, can_split, PURPLE, 10)
        panel(CANVAS, pygame.Rect(72, 336, 496, 20))
        text(CANVAS, self.message, 320, 346, 9, GOLD, True, True)


class ZhaJinHuaGame(BaseGame):
    def __init__(self, app):
        super().__init__(app)
        self.reset()

    def reset(self):
        self.player_cards = []
        self.dealer_cards = []
        self.pot = 0
        self.base = 0
        self.round_no = 0
        self.player_paid = 0
        self.playing = False
        self.reveal = False
        self.message = "设置底注后开始"

    def on_enter(self):
        self.app.bet_input = str(min(max(100, self.app.get_bet()), max(1, self.app.chips)))

    def leave(self):
        if self.playing:
            self.playing = False

    def start(self):
        bet = self.app.get_bet(1)
        if self.app.chips < bet:
            self.message = "筹码不足"
            return
        self.app.chips -= bet
        self.player_paid = bet
        deck = make_deck()
        self.player_cards = [deck.pop(), deck.pop(), deck.pop()]
        self.dealer_cards = [deck.pop(), deck.pop(), deck.pop()]
        self.pot = bet * 2
        self.base = bet
        self.round_no = 1
        self.playing = True
        self.reveal = False
        self.message = "第 1 轮：跟注、加注、比牌或弃牌"

    def dealer_response(self, amount, raised=False):
        strength = zjh_score(self.dealer_cards)[0]
        fold_chance = 0.42 - strength * 0.075 + (0.08 if raised else 0)
        if random.random() < max(0.04, fold_chance):
            self.app.chips += self.pot
            self.playing = False
            self.reveal = True
            self.message = f"荷官弃牌，你赢得底池 ${self.pot}"
            self.app.record("zjh", "win", self.pot - self.player_paid)
            return
        self.pot += amount
        self.round_no += 1
        if self.round_no > 3:
            self.compare(False)
        else:
            self.message = f"荷官跟注，第 {self.round_no} 轮"

    def call(self):
        if not self.playing:
            self.start()
            return
        amount = self.base
        if self.app.chips < amount:
            self.message = "筹码不足以跟注"
            return
        self.app.chips -= amount
        self.player_paid += amount
        self.pot += amount
        self.dealer_response(amount)

    def raise_bet(self):
        if not self.playing:
            return
        amount = self.base * 2
        if self.app.chips < amount:
            self.message = "筹码不足以加注"
            return
        self.app.chips -= amount
        self.player_paid += amount
        self.pot += amount
        self.base *= 2
        self.dealer_response(amount, True)

    def compare(self, manual=True):
        if not self.playing:
            return
        fee = self.base if manual else 0
        if self.app.chips < fee:
            self.message = "筹码不足以比牌"
            return
        self.app.chips -= fee
        self.player_paid += fee
        self.pot += fee
        self.reveal = True
        self.playing = False
        ps = zjh_score(self.player_cards)
        ds = zjh_score(self.dealer_cards)
        extra = []
        if ps > ds:
            self.app.chips += self.pot
            if ps[0] >= 3:
                extra.append("zjh_flush")
            if ps[0] == 5:
                extra.append("zjh_baozi")
            self.message = f"你用{zjh_name(ps)}赢得 ${self.pot}"
            self.app.record("zjh", "win", self.pot - self.player_paid, {"achievements": extra})
        elif ps < ds:
            self.message = f"荷官用{zjh_name(ds)}获胜"
            self.app.record("zjh", "loss", -self.player_paid)
        else:
            share = self.pot // 2
            self.app.chips += share
            self.message = "双方牌型完全相同，平分底池"
            self.app.record("zjh", "tie", share - self.player_paid)

    def fold(self):
        if not self.playing:
            return
        self.playing = False
        self.reveal = True
        self.message = "你弃牌，荷官赢得底池"
        self.app.record("zjh", "loss", -self.player_paid)

    def handle_key(self, event):
        if event.key in (pygame.K_SPACE, pygame.K_c):
            self.call()
        elif event.key == pygame.K_r:
            self.raise_bet()
        elif event.key == pygame.K_v:
            self.compare()
        elif event.key == pygame.K_f:
            self.fold()

    def handle_click(self, pos):
        if pygame.Rect(42, 292, 90, 28).collidepoint(pos):
            self.app.active_input = "bet_input"
        elif pygame.Rect(138, 292, 50, 28).collidepoint(pos):
            self.app.change_bet(-100)
        elif pygame.Rect(194, 292, 50, 28).collidepoint(pos):
            self.app.change_bet(100)
        elif pygame.Rect(266, 292, 78, 32).collidepoint(pos):
            self.call()
        elif pygame.Rect(350, 292, 78, 32).collidepoint(pos):
            self.raise_bet()
        elif pygame.Rect(434, 292, 78, 32).collidepoint(pos):
            self.compare()
        elif pygame.Rect(518, 292, 78, 32).collidepoint(pos):
            self.fold()

    def draw(self, mouse):
        CANVAS.fill((24, 17, 21))
        self.app.common_top(CANVAS, "炸金花", mouse)
        pygame.draw.ellipse(CANVAS, BLACK, (35, 56, 570, 220))
        pygame.draw.ellipse(CANVAS, DARK_GOLD, (40, 60, 560, 212))
        pygame.draw.ellipse(CANVAS, (91, 35, 39), (47, 67, 546, 198))
        draw_dealer(CANVAS, 320, 80)
        text(CANVAS, "荷官", 320, 119, 10, CREAM, True, True)
        for i, card in enumerate(self.dealer_cards):
            draw_card(CANVAS, card, 245 + i * 50, 128, not self.reveal, small=True)
        text(CANVAS, f"底池 ${self.pot:,}", 320, 193, 12, GOLD, True, True)
        for i, card in enumerate(self.player_cards):
            draw_card(CANVAS, card, 245 + i * 50, 205, small=True)
        if self.player_cards:
            text(CANVAS, f"你的牌：{zjh_name(zjh_score(self.player_cards))}", 420, 242, 9, CREAM, True, True)
        input_box(CANVAS, pygame.Rect(42, 292, 90, 28), self.app.bet_input, self.app.active_input == "bet_input", "底注")
        button(CANVAS, pygame.Rect(138, 292, 50, 28), "-100", mouse, True, DARK_GOLD, 8)
        button(CANVAS, pygame.Rect(194, 292, 50, 28), "+100", mouse, True, BLUE, 8)
        button(CANVAS, pygame.Rect(266, 292, 78, 32), "跟注/开始", mouse, True, BLUE, 9)
        button(CANVAS, pygame.Rect(350, 292, 78, 32), "加注", mouse, self.playing, RED, 10)
        button(CANVAS, pygame.Rect(434, 292, 78, 32), "比牌", mouse, self.playing, PURPLE, 10)
        button(CANVAS, pygame.Rect(518, 292, 78, 32), "弃牌", mouse, self.playing, GRAY, 10)
        panel(CANVAS, pygame.Rect(55, 335, 530, 20))
        text(CANVAS, self.message, 320, 345, 9, GOLD, True, True)


class DiceGame(BaseGame):
    def __init__(self, app):
        super().__init__(app)
        self.reset()

    def reset(self):
        self.bet_type = "big"
        self.target_sum = 10
        self.dice = [1, 1, 1]
        self.history = []
        self.message = "选择下注项目后掷骰子"
        self.rolling_until = 0

    def on_enter(self):
        self.app.bet_input = str(min(max(100, self.app.get_bet()), max(1, self.app.chips)))

    def leave(self):
        pass

    def payout_multiplier(self, total):
        return {4: 50, 5: 18, 6: 14, 7: 12, 8: 8, 9: 6, 10: 6, 11: 6, 12: 6, 13: 8, 14: 12, 15: 14, 16: 18, 17: 50}[total]

    def roll(self):
        if self.rolling_until:
            return
        bet = self.app.get_bet(1)
        if self.app.chips < bet:
            self.message = "筹码不足"
            return
        self.app.chips -= bet
        self.pending_bet = bet
        self.rolling_until = pygame.time.get_ticks() + 650
        self.message = "骰子滚动中……"

    def resolve(self):
        bet = self.pending_bet
        self.dice = [random.randint(1, 6) for _ in range(3)]
        total = sum(self.dice)
        triple = len(set(self.dice)) == 1
        win = False
        multiplier = 0
        extra = []
        if self.bet_type == "big":
            win = 11 <= total <= 17 and not triple
            multiplier = 1
        elif self.bet_type == "small":
            win = 4 <= total <= 10 and not triple
            multiplier = 1
        elif self.bet_type == "odd":
            win = total % 2 == 1 and not triple
            multiplier = 1
        elif self.bet_type == "even":
            win = total % 2 == 0 and not triple
            multiplier = 1
        elif self.bet_type == "sum":
            win = total == self.target_sum
            multiplier = self.payout_multiplier(self.target_sum)
            if win:
                extra.append("dice_exact")
        elif self.bet_type == "triple":
            win = triple
            multiplier = 30
            if win:
                extra.append("dice_triple")
        if win:
            payout = bet * (multiplier + 1)
            self.app.chips += payout
            net = payout - bet
            self.message = f"点数 {total}，中奖！净赢 ${net}"
            self.app.record("dice", "win", net, {"achievements": extra})
        else:
            self.message = f"点数 {total}，未中奖"
            self.app.record("dice", "loss", -bet)
        self.history.insert(0, (self.dice[:], total))
        self.history = self.history[:5]
        self.rolling_until = 0

    def update(self):
        if self.rolling_until:
            self.dice = [random.randint(1, 6) for _ in range(3)]
            if pygame.time.get_ticks() >= self.rolling_until:
                self.resolve()

    def handle_key(self, event):
        keys = {pygame.K_1: "big", pygame.K_2: "small", pygame.K_3: "odd", pygame.K_4: "even", pygame.K_5: "sum", pygame.K_6: "triple"}
        if event.key in keys:
            self.bet_type = keys[event.key]
        elif event.key == pygame.K_SPACE:
            self.roll()

    def handle_click(self, pos):
        options = ["big", "small", "odd", "even", "sum", "triple"]
        for i, key in enumerate(options):
            if pygame.Rect(34 + i * 96, 230, 88, 29).collidepoint(pos):
                self.bet_type = key
        if pygame.Rect(240, 273, 38, 26).collidepoint(pos):
            self.target_sum = max(4, self.target_sum - 1)
        elif pygame.Rect(330, 273, 38, 26).collidepoint(pos):
            self.target_sum = min(17, self.target_sum + 1)
        elif pygame.Rect(42, 306, 90, 28).collidepoint(pos):
            self.app.active_input = "bet_input"
        elif pygame.Rect(138, 306, 50, 28).collidepoint(pos):
            self.app.change_bet(-100)
        elif pygame.Rect(194, 306, 50, 28).collidepoint(pos):
            self.app.change_bet(100)
        elif pygame.Rect(470, 300, 130, 38).collidepoint(pos):
            self.roll()

    def draw(self, mouse):
        CANVAS.fill((22, 16, 28))
        self.app.common_top(CANVAS, "幸运骰子", mouse)
        panel(CANVAS, pygame.Rect(40, 57, 560, 158), GOLD, (45, 31, 62))
        for i, value in enumerate(self.dice):
            draw_die(CANVAS, value, 205 + i * 78, 88, 58)
        total = sum(self.dice)
        text(CANVAS, f"总点数 {total}", 320, 178, 14, GOLD, True, True)
        names = [("大 1:1", "big"), ("小 1:1", "small"), ("单 1:1", "odd"), ("双 1:1", "even"), ("点数", "sum"), ("围骰 30:1", "triple")]
        colors = [RED, BLUE, PURPLE, GREEN, ORANGE, DARK_RED]
        for i, (label, key) in enumerate(names):
            button(CANVAS, pygame.Rect(34 + i * 96, 230, 88, 29), label, mouse, True, GOLD if self.bet_type == key else colors[i], 8)
        text(CANVAS, "指定点数", 205, 279, 9, CREAM, True, True)
        button(CANVAS, pygame.Rect(240, 273, 38, 26), "-", mouse, True, DARK_GOLD, 12)
        panel(CANVAS, pygame.Rect(282, 273, 44, 26), GOLD, INPUT_BG)
        text(CANVAS, self.target_sum, 304, 286, 12, BLACK, True, True)
        button(CANVAS, pygame.Rect(330, 273, 38, 26), "+", mouse, True, BLUE, 12)
        text(CANVAS, f"赔率 {self.payout_multiplier(self.target_sum)}:1", 407, 279, 9, GOLD, True, True)
        input_box(CANVAS, pygame.Rect(42, 306, 90, 28), self.app.bet_input, self.app.active_input == "bet_input", "下注")
        button(CANVAS, pygame.Rect(138, 306, 50, 28), "-100", mouse, True, DARK_GOLD, 8)
        button(CANVAS, pygame.Rect(194, 306, 50, 28), "+100", mouse, True, BLUE, 8)
        panel(CANVAS, pygame.Rect(258, 306, 202, 28))
        text(CANVAS, self.message, 359, 320, 8, GOLD, True, True)
        button(CANVAS, pygame.Rect(470, 300, 130, 38), "掷骰子", mouse, not self.rolling_until and self.app.chips > 0, GREEN, 13)
        text(CANVAS, "大/小与单/双遇到围骰均判输", 320, 350, 8, GRAY, True)


def main():
    app = CasinoApp()
    running = True
    while running:
        mx, my = pygame.mouse.get_pos()
        mouse = (mx // SCALE, my // SCALE)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if app.active_input == "holdem_raise":
                    value = app.holdem.raise_input
                    if event.key == pygame.K_BACKSPACE:
                        app.holdem.raise_input = value[:-1]
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        app.active_input = None
                    elif event.unicode.isdigit() and len(value) < 9:
                        app.holdem.raise_input = ("" if value == "0" else value) + event.unicode
                else:
                    app.handle_key(event)
            elif event.type == pygame.MOUSEWHEEL and app.scene == "profile":
                app.profile_scroll -= event.y
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                app.handle_click((event.pos[0] // SCALE, event.pos[1] // SCALE))
        app.update()
        TEXT_QUEUE.clear()
        app.draw(mouse)
        WINDOW.blit(pygame.transform.scale(CANVAS, (VW * SCALE, VH * SCALE)), (0, 0))
        flush_crisp_text()
        pygame.display.flip()
        CLOCK.tick(FPS)
    app.save()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
