import itertools
import json
import math
import os
import random
import sys
from array import array
from datetime import datetime

import pygame

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

VW, VH = 640, 360
SCALE = 2
WINDOW = pygame.display.set_mode((VW * SCALE, VH * SCALE))
pygame.display.set_caption("Pixel Solver Poker & Blackjack")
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
PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pixel_solver_profile.json")
OLD_PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pixel_casino_profile.json")

RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
SUITS = ["S", "H", "D", "C"]
RANK_VALUE = {rank: i + 2 for i, rank in enumerate(RANKS)}

HOLDEM_TABLES = [
    {"name": "初级场", "sb": 25, "bb": 50, "color": (54, 142, 82)},
    {"name": "中级场", "sb": 100, "bb": 200, "color": (48, 105, 178)},
    {"name": "高级场", "sb": 500, "bb": 1000, "color": (153, 54, 66)},
]

# All bots use the same range-aware solver policy. Labels only identify seats.
BOT_PROFILES = {
    1: {"label": "SOLVER"},
    2: {"label": "SOLVER"},
    3: {"label": "SOLVER"},
    4: {"label": "SOLVER"},
    5: {"label": "SOLVER"},
    6: {"label": "SOLVER"},
}

ACHIEVEMENTS = [
    {"id": "first_game", "title": "首次训练", "desc": "完成任意一局游戏", "xp": 25},
    {"id": "first_win", "title": "击败机器", "desc": "第一次赢得游戏", "xp": 60},
    {"id": "tour", "title": "双栖玩家", "desc": "玩过德州与 Blackjack", "xp": 100},
    {"id": "streak3", "title": "三连胜", "desc": "连续赢下 3 局", "xp": 100},
    {"id": "streak5", "title": "五连胜", "desc": "连续赢下 5 局", "xp": 180},
    {"id": "bank10k", "title": "筹码翻倍", "desc": "筹码达到 10,000", "xp": 120},
    {"id": "bank25k", "title": "高额玩家", "desc": "筹码达到 25,000", "xp": 220},
    {"id": "veteran", "title": "训练常客", "desc": "完成 25 局", "xp": 130},
    {"id": "century", "title": "百局训练", "desc": "完成 100 局", "xp": 360},
    {"id": "holdem_win", "title": "突破 Solver", "desc": "赢下一局七人无限注德州", "xp": 90},
    {"id": "holdem_allin", "title": "正确的全下", "desc": "德州扑克全下并获胜", "xp": 150},
    {"id": "holdem_flush", "title": "强牌兑现", "desc": "用同花或更高牌型赢下德州", "xp": 140},
    {"id": "blackjack_natural", "title": "Blackjack!", "desc": "拿到天然 21 点", "xp": 140},
    {"id": "blackjack_split", "title": "分牌获利", "desc": "分牌后至少赢下一手", "xp": 130},
    {"id": "blackjack_five", "title": "五张不爆", "desc": "五张牌不爆并获胜", "xp": 160},
    {"id": "big_win", "title": "单局大胜", "desc": "单局净赢至少 10,000", "xp": 260},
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


class SoundManager:
    """Generate short retro sound effects in memory; no audio files are required."""

    SAMPLE_RATE = 44100

    def __init__(self, enabled=True):
        self.enabled = bool(enabled)
        self.available = False
        self.sounds = {}
        self.last_played = {}

        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(self.SAMPLE_RATE, -16, 1, 512)
            pygame.mixer.set_num_channels(16)
            self.available = True
            self._build_sounds()
        except pygame.error:
            self.available = False

    def _tone(self, frequency, milliseconds, volume=0.2, waveform="square", slide=0.0):
        count = max(1, int(self.SAMPLE_RATE * milliseconds / 1000))
        samples = array("h")
        phase = 0.0
        attack = max(1, int(count * 0.08))
        release = max(1, int(count * 0.22))

        for index in range(count):
            progress = index / max(1, count - 1)
            current_frequency = max(20.0, frequency + slide * progress)
            phase += 2.0 * math.pi * current_frequency / self.SAMPLE_RATE

            if waveform == "triangle":
                wave = 2.0 / math.pi * math.asin(math.sin(phase))
            elif waveform == "sine":
                wave = math.sin(phase)
            else:
                wave = 1.0 if math.sin(phase) >= 0 else -1.0

            envelope = min(1.0, index / attack, (count - index) / release)
            samples.append(int(32767 * volume * max(0.0, envelope) * wave))

        return samples

    def _sequence(self, notes, gap_ms=8):
        samples = array("h")
        gap = array("h", [0] * int(self.SAMPLE_RATE * gap_ms / 1000))
        for note in notes:
            frequency, duration, volume, waveform, slide = note
            samples.extend(self._tone(frequency, duration, volume, waveform, slide))
            samples.extend(gap)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _noise(self, milliseconds=75, volume=0.11):
        count = max(1, int(self.SAMPLE_RATE * milliseconds / 1000))
        rng = random.Random(71237)
        samples = array("h")
        previous = 0.0
        for index in range(count):
            progress = index / max(1, count - 1)
            raw = rng.uniform(-1.0, 1.0)
            previous = previous * 0.45 + raw * 0.55
            envelope = (1.0 - progress) ** 1.8
            samples.append(int(32767 * volume * envelope * previous))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _build_sounds(self):
        q = "square"
        t = "triangle"
        s = "sine"
        self.sounds = {
            "click": self._sequence([(900, 35, 0.09, q, 120)]),
            "check": self._sequence([(520, 42, 0.08, t, 0)]),
            "deal": self._noise(78, 0.12),
            "chips": self._sequence([
                (690, 34, 0.12, q, 60),
                (1030, 46, 0.10, q, -40),
            ], 3),
            "raise": self._sequence([
                (420, 48, 0.11, t, 80),
                (700, 52, 0.12, q, 80),
                (990, 70, 0.11, q, 40),
            ], 4),
            "fold": self._sequence([(430, 95, 0.11, t, -270)]),
            "allin": self._sequence([
                (250, 65, 0.13, q, 70),
                (500, 70, 0.13, q, 100),
                (1000, 125, 0.14, q, 180),
            ], 5),
            "win": self._sequence([
                (523, 72, 0.12, q, 0),
                (659, 72, 0.12, q, 0),
                (784, 72, 0.12, q, 0),
                (1047, 150, 0.13, q, 60),
            ], 6),
            "loss": self._sequence([
                (440, 95, 0.11, t, -30),
                (330, 110, 0.11, t, -30),
                (220, 180, 0.12, t, -50),
            ], 8),
            "tie": self._sequence([
                (520, 85, 0.09, s, 0),
                (520, 110, 0.09, s, 0),
            ], 20),
            "achievement": self._sequence([
                (784, 55, 0.10, q, 40),
                (988, 65, 0.11, q, 40),
                (1319, 145, 0.12, q, 80),
            ], 5),
            "blackjack": self._sequence([
                (659, 55, 0.11, q, 0),
                (988, 55, 0.12, q, 0),
                (1319, 60, 0.12, q, 0),
                (1760, 145, 0.12, q, 80),
            ], 4),
            "split": self._sequence([
                (720, 55, 0.10, q, -80),
                (520, 55, 0.10, q, 80),
                (720, 90, 0.11, q, 0),
            ], 6),
            "double": self._sequence([
                (500, 55, 0.11, q, 80),
                (760, 60, 0.12, q, 100),
                (1120, 95, 0.12, q, 80),
            ], 4),
            "reset": self._sequence([
                (240, 75, 0.11, t, 80),
                (480, 75, 0.11, t, 80),
                (720, 125, 0.12, t, 100),
            ], 7),
            "toggle": self._sequence([(1050, 65, 0.09, q, 90)]),
        }

        for sound in self.sounds.values():
            sound.set_volume(0.72)

    def play(self, name, cooldown=0):
        if not self.enabled or not self.available or name not in self.sounds:
            return
        now = pygame.time.get_ticks()
        if cooldown and now - self.last_played.get(name, -100000) < cooldown:
            return
        self.last_played[name] = now
        self.sounds[name].play()

    def toggle(self):
        if self.enabled:
            self.play("toggle")
            self.enabled = False
        else:
            self.enabled = True
            self.play("toggle")
        return self.enabled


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


def estimate_equity(hole, community, opponents=1, samples=120):
    """Monte-Carlo showdown equity against the actual number of opponents."""
    opponents = max(1, min(6, int(opponents)))
    known = set(hole + community)
    remaining = [(r, s) for s in SUITS for r in RANKS if (r, s) not in known]
    board_needed = 5 - len(community)
    cards_needed = opponents * 2 + board_needed
    if cards_needed > len(remaining):
        return 0.0

    equity = 0.0
    for _ in range(max(1, samples)):
        drawn = random.sample(remaining, cards_needed)
        board = community + drawn[opponents * 2:]
        own = best_hand(hole + board)
        scores = [own]
        for i in range(opponents):
            enemy = drawn[i * 2:i * 2 + 2]
            scores.append(best_hand(enemy + board))
        top = max(scores)
        if own == top:
            equity += 1.0 / sum(score == top for score in scores)
    return equity / max(1, samples)


def chen_score(cards):
    """Chen-style preflop score.  Roughly 0 to 20, with AA equal to 20."""
    (r1, s1), (r2, s2) = cards
    a, b = RANK_VALUE[r1], RANK_VALUE[r2]
    high, low = max(a, b), min(a, b)
    base = {
        14: 10.0, 13: 8.0, 12: 7.0, 11: 6.0, 10: 5.0,
        9: 4.5, 8: 4.0, 7: 3.5, 6: 3.0, 5: 2.5,
        4: 2.0, 3: 1.5, 2: 1.0,
    }[high]
    if a == b:
        return min(20.0, max(5.0, base * 2.0))
    score = base + (2.0 if s1 == s2 else 0.0)
    gap = high - low - 1
    if gap == 1:
        score -= 1.0
    elif gap == 2:
        score -= 2.0
    elif gap == 3:
        score -= 4.0
    elif gap >= 4:
        score -= 5.0
    if gap <= 1 and high < 12:
        score += 1.0
    return max(0.0, min(20.0, score))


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
    games = ["holdem", "blackjack"]
    return {
        "chips": DEFAULT_CHIPS,
        "sound_on": True,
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
            "game_rounds": {g: 0 for g in games},
            "game_wins": {g: 0 for g in games},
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
        if achievement_id not in ACH_BY_ID or achievement_id in self.app.profile["unlocked"]:
            return
        achievement = ACH_BY_ID[achievement_id]
        self.app.profile["unlocked"][achievement_id] = datetime.now().strftime("%Y-%m-%d")
        self.app.profile["stats"]["xp"] += achievement["xp"]
        self.queue.append(achievement_id)
        self.app.sound.play("achievement", 150)
        self.app.save()

    def check_common(self):
        s = self.app.profile["stats"]
        checks = {
            "first_game": s["rounds"] >= 1,
            "first_win": s["wins"] >= 1,
            "tour": all(g in s["visited_games"] for g in ("holdem", "blackjack")),
            "streak3": s["best_streak"] >= 3,
            "streak5": s["best_streak"] >= 5,
            "bank10k": self.app.chips >= 10_000,
            "bank25k": self.app.chips >= 25_000,
            "veteran": s["rounds"] >= 25,
            "century": s["rounds"] >= 100,
            "big_win": s["biggest_win"] >= 10_000,
        }
        for achievement_id, okay in checks.items():
            if okay:
                self.unlock(achievement_id)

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
        achievement = ACH_BY_ID[self.active]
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
        text(surface, achievement["title"], x + 53, 34, 13, WHITE, False, True)
        text(surface, f"+{achievement['xp']} XP", x + 218, 48, 9, CREAM, True, True)


class CasinoApp:
    def __init__(self):
        self.profile = self.load()
        self.sound = SoundManager(self.profile.get("sound_on", True))
        self.chips = max(0, int(self.profile.get("chips", DEFAULT_CHIPS)))
        self.bet_input = "100"
        self.active_input = None
        self.scene = "lobby"
        self.message = "选择训练模式"
        self.profile_scroll = 0
        self.profile_return_scene = "lobby"
        self.profile_reset_confirm_until = 0
        self.profile_notice = ""
        self.achievements = AchievementManager(self)
        self.holdem = HoldemGame(self)
        self.blackjack = BlackjackGame(self)
        self.current_game = None

    def load(self):
        profile = new_profile()
        source = PROFILE_PATH if os.path.exists(PROFILE_PATH) else OLD_PROFILE_PATH
        try:
            with open(source, "r", encoding="utf-8") as file:
                data = json.load(file)
            profile["chips"] = max(0, int(data.get("chips", DEFAULT_CHIPS)))
            profile["sound_on"] = bool(data.get("sound_on", True))
            if isinstance(data.get("unlocked"), dict):
                for achievement_id, date in data["unlocked"].items():
                    if achievement_id in ACH_BY_ID:
                        profile["unlocked"][achievement_id] = date
            old_stats = data.get("stats", {})
            stats = profile["stats"]
            for key in ("rounds", "wins", "losses", "ties", "current_streak", "best_streak", "biggest_win", "biggest_balance", "xp"):
                if key in old_stats:
                    stats[key] = old_stats[key]
            stats["visited_games"] = [g for g in old_stats.get("visited_games", []) if g in ("holdem", "blackjack")]
            for group in ("game_rounds", "game_wins"):
                old_group = old_stats.get(group, {})
                for game_id in ("holdem", "blackjack"):
                    stats[group][game_id] = int(old_group.get(game_id, 0))
        except (OSError, ValueError, TypeError):
            pass
        return profile

    def save(self):
        self.profile["chips"] = self.chips
        self.profile["sound_on"] = self.sound.enabled
        self.profile["starting_chips"] = DEFAULT_CHIPS
        try:
            with open(PROFILE_PATH, "w", encoding="utf-8") as file:
                json.dump(self.profile, file, ensure_ascii=False, indent=2)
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
        stats = self.profile["stats"]
        stats["rounds"] += 1
        stats["game_rounds"][game_id] += 1
        if result == "win":
            stats["wins"] += 1
            stats["game_wins"][game_id] += 1
            stats["current_streak"] += 1
            stats["best_streak"] = max(stats["best_streak"], stats["current_streak"])
        elif result == "loss":
            stats["losses"] += 1
            stats["current_streak"] = 0
        else:
            stats["ties"] += 1
            stats["current_streak"] = 0
        stats["biggest_win"] = max(stats["biggest_win"], max(0, net))
        self.sound.play("win" if result == "win" else "loss" if result == "loss" else "tie", 120)
        stats["biggest_balance"] = max(stats["biggest_balance"], self.chips)
        self.achievements.check_common()
        if result == "win":
            self.achievements.unlock("holdem_win" if game_id == "holdem" else "first_win")
        for achievement_id in extra.get("achievements", []):
            self.achievements.unlock(achievement_id)
        self.save()

    def restart(self):
        if self.chips > 0:
            self.message = "只有输光全部筹码后才能重新开始"
            return
        self.chips = DEFAULT_CHIPS
        self.current_game = None
        self.scene = "lobby"
        self.active_input = None
        self.message = f"重新开始：获得 ${DEFAULT_CHIPS:,} 虚拟筹码"
        self.holdem.reset()
        self.blackjack.reset()
        self.sound.play("reset")
        self.save()

    def toggle_sound(self):
        enabled = self.sound.toggle()
        self.profile["sound_on"] = enabled
        self.message = "音效已开启" if enabled else "音效已关闭"
        self.save()

    def request_profile_reset(self):
        now = pygame.time.get_ticks()

        if now <= self.profile_reset_confirm_until:
            self.reset_player_profile()
            return

        self.profile_reset_confirm_until = now + 5000
        self.profile_notice = "再次点击“确认重置”以清空档案"

    def reset_player_profile(self):
        current_chips = self.chips
        current_sound = self.sound.enabled

        self.profile = new_profile()
        self.profile["chips"] = current_chips
        self.profile["sound_on"] = current_sound
        self.profile["starting_chips"] = DEFAULT_CHIPS
        self.profile_scroll = 0
        self.profile_reset_confirm_until = 0
        self.profile_notice = "档案已重置；当前筹码保持不变"

        self.achievements.queue.clear()
        self.achievements.active = None
        self.achievements.started = 0
        self.achievements.ends = 0

        self.sound.play("reset")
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
            value = ("" if value == "0" else value) + event.unicode
        setattr(self, attr, value)
        return True

    def common_top(self, surface, title, mouse):
        pygame.draw.rect(surface, DARK_RED, (0, 0, VW, 42))
        pygame.draw.rect(surface, GOLD, (0, 40, VW, 2))
        text(surface, title, 14, 11, 15, GOLD, False, True, True)
        text(surface, f"虚拟筹码 ${self.chips:,}", 242, 13, 10, WHITE, False, True)
        sound_label = "音效开" if self.sound.enabled else "静音"
        button(surface, pygame.Rect(414, 7, 61, 27), sound_label, mouse, True, BLUE if self.sound.enabled else GRAY, 8)
        button(surface, pygame.Rect(480, 7, 68, 27), "档案", mouse, True, DARK_GOLD, 10)
        button(surface, pygame.Rect(553, 7, 74, 27), "大厅", mouse, True, DARK_GOLD, 10)

    def game_common_click(self, pos):
        if pygame.Rect(414, 7, 61, 27).collidepoint(pos):
            self.toggle_sound()
            return True
        if pygame.Rect(480, 7, 68, 27).collidepoint(pos):
            self.profile_return_scene = self.scene
            self.scene = "profile"
            self.active_input = None
            return True
        if pygame.Rect(553, 7, 74, 27).collidepoint(pos):
            self.return_lobby()
            return True
        return False

    def lobby_rects(self):
        return {
            "profile": pygame.Rect(18, 75, 92, 29),
            "balance": pygame.Rect(120, 75, 382, 29),
            "restart": pygame.Rect(512, 75, 110, 29),
            "sound": pygame.Rect(528, 18, 94, 27),
            "holdem": pygame.Rect(42, 132, 268, 150),
            "blackjack": pygame.Rect(330, 132, 268, 150),
        }

    def draw_lobby_card(self, surface, rect, title, subtitle, color, icon, mouse):
        hover = rect.collidepoint(mouse)
        fill = tuple(min(255, c + 20) for c in color) if hover else color
        panel(surface, rect, GOLD, fill)
        pygame.draw.rect(surface, PANEL_2, (rect.x + 16, rect.y + 18, 66, 66))
        pygame.draw.rect(surface, CREAM, (rect.x + 16, rect.y + 18, 66, 66), 2)
        text(surface, icon, rect.x + 49, rect.y + 51, 25, WHITE, True, True)
        text(surface, title, rect.x + 98, rect.y + 22, 15, WHITE, False, True)
        wrapped(surface, subtitle, pygame.Rect(rect.x + 98, rect.y + 49, rect.width - 112, 70), 9, CREAM, 5)
        text(surface, "点击进入", rect.centerx, rect.bottom - 18, 9, GOLD, True, True)

    def draw_lobby(self, mouse):
        CANVAS.fill((18, 19, 29))
        for x in range(0, VW, 16):
            pygame.draw.rect(CANVAS, GOLD if x % 32 == 0 else RED, (x + 4, 8, 5, 5))
        text(CANVAS, "PIXEL SOLVER CLUB", 320, 28, 22, GOLD, True, True, True)
        text(CANVAS, "GTO-inspired 德州训练 + Blackjack", 320, 54, 9, CREAM, True, True)
        rects = self.lobby_rects()
        button(CANVAS, rects["sound"], "音效：开" if self.sound.enabled else "音效：关", mouse, True, BLUE if self.sound.enabled else GRAY, 8)
        button(CANVAS, rects["profile"], "玩家档案", mouse, True, DARK_GOLD, 9)
        panel(CANVAS, rects["balance"], GOLD, PANEL_2)
        text(CANVAS, f"当前虚拟筹码  ${self.chips:,}", rects["balance"].centerx, rects["balance"].centery, 11, WHITE, True, True)
        button(CANVAS, rects["restart"], "输光后重开", mouse, self.chips <= 0, RED, 9)
        self.draw_lobby_card(
            CANVAS, rects["holdem"], "7人 Solver 德州",
            "范围感知蒙特卡洛、位置开池、3-bet/4-bet、底池赔率、MDF、阻断牌与混合策略。",
            GREEN, "GTO", mouse,
        )
        self.draw_lobby_card(
            CANVAS, rects["blackjack"], "BLACKJACK",
            "六副牌、天然 3:2、要牌、停牌、双倍与一次分牌。",
            PURPLE, "21", mouse,
        )
        text(CANVAS, self.message, 320, 314, 9, GOLD, True, True)
        text(CANVAS, "真正实时求解器需要离线训练；本模式采用可实时运行的 Solver 近似策略", 320, 337, 8, GRAY, True)
        text(CANVAS, "资金不能自定义；只有筹码归零后才能固定以 5,000 重新开始", 320, 351, 8, GRAY, True)

    def draw_profile(self, mouse):
        CANVAS.fill((18, 20, 29))
        pygame.draw.rect(CANVAS, DARK_RED, (0, 0, VW, 48))
        pygame.draw.rect(CANVAS, GOLD, (0, 46, VW, 2))
        text(CANVAS, "玩家档案", 18, 12, 19, GOLD, False, True, True)
        text(CANVAS, "德州 Solver 与 Blackjack 统计", 132, 19, 9, CREAM)

        reset_pending = pygame.time.get_ticks() <= self.profile_reset_confirm_until
        reset_label = "确认重置" if reset_pending else "重置档案"
        button(CANVAS, pygame.Rect(386, 9, 62, 27), "音效开" if self.sound.enabled else "静音", mouse, True, BLUE if self.sound.enabled else GRAY, 8)
        button(CANVAS, pygame.Rect(454, 9, 90, 27), reset_label, mouse, True, RED, 9)
        button(CANVAS, pygame.Rect(552, 9, 74, 27), "返回", mouse, True, DARK_GOLD, 10)

        if self.profile_notice:
            notice_color = LIGHT_RED if reset_pending else GOLD
            text(CANVAS, self.profile_notice, 320, 42, 7, notice_color, True, True)

        stats = self.profile["stats"]
        level = 1 + stats["xp"] // 300
        left = pygame.Rect(16, 60, 198, 284)
        panel(CANVAS, left)
        text(CANVAS, f"训练等级 {level}", 30, 74, 14, GOLD, False, True)
        text(CANVAS, f"XP {stats['xp']}", 30, 96, 9, CREAM)
        progress = stats["xp"] % 300
        pygame.draw.rect(CANVAS, DARK_GRAY, (30, 114, 170, 10))
        pygame.draw.rect(CANVAS, BLUE, (30, 114, int(170 * progress / 300), 10))
        pygame.draw.rect(CANVAS, WHITE, (30, 114, 170, 10), 1)
        rows = [
            ("当前筹码", f"${self.chips:,}"),
            ("总局数", stats["rounds"]),
            ("胜 / 负 / 平", f"{stats['wins']} / {stats['losses']} / {stats['ties']}"),
            ("当前连胜", stats["current_streak"]),
            ("最高连胜", stats["best_streak"]),
            ("最大单局收益", f"${stats['biggest_win']:,}"),
            ("最高资产", f"${stats['biggest_balance']:,}"),
            ("德州胜局", f"{stats['game_wins']['holdem']}/{stats['game_rounds']['holdem']}"),
            ("21点胜局", f"{stats['game_wins']['blackjack']}/{stats['game_rounds']['blackjack']}"),
        ]
        y = 143
        for label, value in rows:
            text(CANVAS, label, 30, y, 8, GRAY, False, True)
            text(CANVAS, value, 188, y, 8, WHITE, True, True)
            y += 20
        right = pygame.Rect(226, 60, 398, 284)
        panel(CANVAS, right)
        text(CANVAS, f"成就 {len(self.profile['unlocked'])}/{len(ACHIEVEMENTS)}", 240, 72, 13, GOLD, False, True)
        maximum = max(0, len(ACHIEVEMENTS) - 7)
        self.profile_scroll = max(0, min(maximum, self.profile_scroll))
        for row, achievement in enumerate(ACHIEVEMENTS[self.profile_scroll:self.profile_scroll + 7]):
            y = 94 + row * 34
            unlocked = achievement["id"] in self.profile["unlocked"]
            rr = pygame.Rect(238, y, 350, 30)
            pygame.draw.rect(CANVAS, (41, 46, 60) if unlocked else (31, 32, 41), rr)
            pygame.draw.rect(CANVAS, GOLD if unlocked else DARK_GRAY, rr, 1)
            text(CANVAS, "★" if unlocked else "?", 254, y + 15, 10, GOLD if unlocked else GRAY, True, True)
            text(CANVAS, achievement["title"], 270, y + 3, 10, WHITE if unlocked else GRAY, False, True)
            text(CANVAS, achievement["desc"], 270, y + 16, 8, CREAM if unlocked else GRAY)
            text(CANVAS, f"{achievement['xp']}XP", 563, y + 15, 8, GOLD if unlocked else GRAY, True, True)
        button(CANVAS, pygame.Rect(594, 98, 20, 40), "▲", mouse, self.profile_scroll > 0, DARK_GOLD, 9)
        button(CANVAS, pygame.Rect(594, 292, 20, 40), "▼", mouse, self.profile_scroll < maximum, DARK_GOLD, 9)

    def handle_key(self, event):
        if event.key == pygame.K_m:
            self.toggle_sound()
            return
        if self.handle_input(event):
            return
        if self.scene == "profile":
            if event.key == pygame.K_ESCAPE:
                self.profile_reset_confirm_until = 0
                self.profile_notice = ""
                self.scene = self.profile_return_scene
            elif event.key == pygame.K_UP:
                self.profile_scroll -= 1
            elif event.key == pygame.K_DOWN:
                self.profile_scroll += 1
            return
        if self.scene == "lobby":
            if event.key == pygame.K_1:
                self.open_game("holdem")
            elif event.key == pygame.K_2:
                self.open_game("blackjack")
            elif event.key == pygame.K_r and self.chips <= 0:
                self.restart()
            return
        if event.key == pygame.K_ESCAPE:
            self.return_lobby()
        elif self.current_game:
            self.current_game.handle_key(event)

    def handle_click(self, pos):
        self.sound.play("click", 35)
        if self.scene == "profile":
            if pygame.Rect(386, 9, 62, 27).collidepoint(pos):
                self.toggle_sound()
            elif pygame.Rect(454, 9, 90, 27).collidepoint(pos):
                self.request_profile_reset()
            elif pygame.Rect(552, 9, 74, 27).collidepoint(pos):
                self.profile_reset_confirm_until = 0
                self.profile_notice = ""
                self.scene = self.profile_return_scene
            elif pygame.Rect(594, 98, 20, 40).collidepoint(pos):
                self.profile_scroll -= 1
            elif pygame.Rect(594, 292, 20, 40).collidepoint(pos):
                self.profile_scroll += 1
            return
        if self.scene == "lobby":
            rects = self.lobby_rects()
            if rects["sound"].collidepoint(pos):
                self.toggle_sound()
            elif rects["restart"].collidepoint(pos):
                self.restart()
            elif rects["profile"].collidepoint(pos):
                self.profile_return_scene = "lobby"
                self.scene = "profile"
            elif rects["holdem"].collidepoint(pos):
                self.open_game("holdem")
            elif rects["blackjack"].collidepoint(pos):
                self.open_game("blackjack")
            return
        if self.game_common_click(pos):
            return
        if self.current_game:
            self.current_game.handle_click(pos)

    def update(self):
        if (
            self.profile_reset_confirm_until
            and pygame.time.get_ticks() > self.profile_reset_confirm_until
        ):
            self.profile_reset_confirm_until = 0
            if self.profile_notice.startswith("再次点击"):
                self.profile_notice = "重置已取消"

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
        self.raises_this_street = 0
        self.last_aggressor = None
        self.equity_cache = {}
        self.range_floor = [0.0] * 7
        self.line_strength = [0.0] * 7
        self.action_serial = 0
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
        self.raises_this_street = 0
        self.last_aggressor = None
        self.equity_cache = {}
        self.range_floor = [0.0] * 7
        self.line_strength = [0.0] * 7
        self.action_serial += 1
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
        self.app.sound.play("deal")
        self.app.sound.play("chips", 80)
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
        self.app.sound.play("check" if needed == 0 else "chips", 45)
        self.update_public_range(seat, "check" if needed == 0 else "call", paid)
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
        self.raises_this_street += 1
        self.last_aggressor = seat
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
        self.app.sound.play("allin" if self.seats[seat]["all_in"] else "raise", 60)
        self.update_public_range(seat, "raise", actual)
        self.after_action(seat)

    def fold(self, seat):
        if seat != self.actor or not self.can_act(seat):
            return
        self.seats[seat]["folded"] = True
        self.seats[seat]["last_action"] = "弃牌"
        self.pending.discard(seat)
        self.acted_since_full_raise.add(seat)
        self.message = f"{self.SEAT_NAMES[seat]} 弃牌"
        self.app.sound.play("fold", 45)
        self.update_public_range(seat, "fold", 0)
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
        self.app.sound.play("deal", 80)
        for seat in self.seats:
            seat["street_bet"] = 0
            if seat["last_action"] not in ("弃牌",):
                seat["last_action"] = ""
        self.current_bet = 0
        self.last_full_raise = self.bb
        self.acted_since_full_raise = set()
        self.raises_this_street = 0
        self.last_aggressor = None
        self.equity_cache = {}
        self.pending = set(self.active_seats())
        street_name = ["翻牌前", "翻牌圈", "转牌圈", "河牌圈"][self.street]
        self.message = f"进入{street_name}"
        if len(self.active_seats()) < 2:
            self.runout_board()
            return
        self.actor = self.next_seat(self.button_seat, lambda i: i in self.pending)
        self.prepare_actor()

    def runout_board(self):
        self.app.sound.play("deal", 80)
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

    def hand_key(self, cards):
        (rank1, suit1), (rank2, suit2) = cards
        value1, value2 = RANK_VALUE[rank1], RANK_VALUE[rank2]
        if value1 == value2:
            return rank1 + rank2
        high_rank = rank1 if value1 > value2 else rank2
        low_rank = rank2 if value1 > value2 else rank1
        return high_rank + low_rank + ("s" if suit1 == suit2 else "o")

    def preflop_quality(self, cards):
        """Continuous 0..1 approximation of a 7-max preflop range ranking."""
        (rank1, suit1), (rank2, suit2) = cards
        value1, value2 = RANK_VALUE[rank1], RANK_VALUE[rank2]
        high, low = max(value1, value2), min(value1, value2)
        if value1 == value2:
            return min(1.0, 0.55 + (high - 2) * 0.0375)
        quality = 0.12 + 0.36 * ((high - 2) / 12) + 0.17 * ((low - 2) / 12)
        if suit1 == suit2:
            quality += 0.085
        gap = high - low
        if gap == 1:
            quality += 0.075
        elif gap == 2:
            quality += 0.035
        elif gap == 3:
            quality -= 0.020
        elif gap == 4:
            quality -= 0.065
        else:
            quality -= 0.115
        if high >= 11 and low >= 10:
            quality += 0.105
        elif high == 14 and low <= 5 and suit1 == suit2:
            quality += 0.055
        if high <= 7 and gap <= 2 and suit1 == suit2:
            quality += 0.025
        return max(0.0, min(1.0, quality))

    def position_name(self, seat):
        distance = (seat - self.button_seat) % 7
        return {0: "BTN", 1: "SB", 2: "BB", 3: "UTG", 4: "MP", 5: "HJ", 6: "CO"}[distance]

    def position_bonus(self, seat):
        return {
            "BTN": 0.040, "CO": 0.030, "HJ": 0.015, "MP": 0.000,
            "UTG": -0.025, "SB": -0.020, "BB": 0.005,
        }[self.position_name(seat)]

    def opening_floor(self, seat):
        # Approximate 7-max solver opening frequencies: UTG tight, BTN widest.
        return {
            "UTG": 0.665,
            "MP": 0.625,
            "HJ": 0.585,
            "CO": 0.525,
            "BTN": 0.445,
            "SB": 0.485,
            "BB": 0.410,
        }[self.position_name(seat)]

    def stable_mix(self, seat, label):
        cards = "".join(rank + suit for rank, suit in self.seats[seat]["cards"])
        board = "".join(rank + suit for rank, suit in self.community)
        token = f"{cards}|{board}|{seat}|{self.button_seat}|{self.street}|{self.pot}|{self.current_bet}|{self.raises_this_street}|{self.action_serial}|{label}"
        number = 2166136261
        for char in token:
            number ^= ord(char)
            number = (number * 16777619) & 0xFFFFFFFF
        return number / 0xFFFFFFFF

    def update_public_range(self, seat, action, amount):
        """Track only information all players can see; hidden cards are never used."""
        self.action_serial += 1
        if action == "fold":
            return
        if self.street == 0:
            if action == "raise":
                base = self.opening_floor(seat) if self.raises_this_street <= 1 else 0.76 + 0.075 * min(2, self.raises_this_street - 2)
                self.range_floor[seat] = max(self.range_floor[seat], min(0.94, base))
                self.line_strength[seat] = min(1.0, self.line_strength[seat] + 0.22)
            elif action == "call":
                self.range_floor[seat] = max(self.range_floor[seat], 0.38 + 0.045 * max(0, self.raises_this_street - 1))
                self.line_strength[seat] = min(1.0, self.line_strength[seat] + 0.055)
            else:
                self.range_floor[seat] = max(self.range_floor[seat], 0.20)
        else:
            if action == "raise":
                pressure = amount / max(1, self.pot)
                self.line_strength[seat] = min(1.0, self.line_strength[seat] + 0.16 + min(0.18, pressure * 0.08))
            elif action == "call":
                self.line_strength[seat] = min(1.0, self.line_strength[seat] + 0.045)

    def draw_strength(self, hole, board):
        cards = hole + board
        if len(board) < 3:
            return 0.0
        suit_counts = {suit: sum(card[1] == suit for card in cards) for suit in SUITS}
        flush_draw = 0.28 if max(suit_counts.values()) == 4 else 0.0
        values = set(RANK_VALUE[rank] for rank, suit in cards)
        if 14 in values:
            values.add(1)
        straight_draw = 0.0
        for start in range(1, 11):
            count = len(values.intersection(range(start, start + 5)))
            if count == 4:
                straight_draw = max(straight_draw, 0.24)
            elif count == 3:
                straight_draw = max(straight_draw, 0.08)
        return min(0.48, flush_draw + straight_draw)

    def board_wetness(self):
        if len(self.community) < 3:
            return 0.0
        suits = [suit for rank, suit in self.community]
        values = sorted(set(RANK_VALUE[rank] for rank, suit in self.community))
        wet = 0.0
        if max(suits.count(suit) for suit in set(suits)) >= 2:
            wet += 0.28
        if len(values) >= 2 and max(values) - min(values) <= 5:
            wet += 0.30
        if len(values) != len(self.community):
            wet += 0.20
        if any(values[i + 1] - values[i] <= 2 for i in range(len(values) - 1)):
            wet += 0.18
        return min(1.0, wet)

    def blocker_score(self, seat):
        hole = self.seats[seat]["cards"]
        if not self.community:
            # A/K blockers are useful in balanced preflop 3-bet and 4-bet bluffs.
            ranks = {rank for rank, suit in hole}
            score = (0.16 if "A" in ranks else 0.0) + (0.09 if "K" in ranks else 0.0)
            if hole[0][1] == hole[1][1]:
                score += 0.03
            return min(0.30, score)
        board_suits = [suit for rank, suit in self.community]
        score = 0.0
        for suit in SUITS:
            if board_suits.count(suit) >= 2:
                for rank, card_suit in hole:
                    if card_suit == suit and rank in ("A", "K"):
                        score += 0.18
        board_values = {RANK_VALUE[rank] for rank, suit in self.community}
        for rank, suit in hole:
            if RANK_VALUE[rank] >= 13 and RANK_VALUE[rank] in board_values:
                score += 0.06
        return min(0.35, score)

    def effective_stack(self, seat):
        opponents = [self.stack(i) for i in self.live_seats() if i != seat]
        return min(self.stack(seat), max(opponents) if opponents else self.stack(seat))

    def sample_range_hand(self, pool, floor):
        chosen = None
        best_quality = -1.0
        attempts = 14 if floor >= 0.70 else 8
        for _ in range(attempts):
            candidate = random.sample(pool, 2)
            quality = self.preflop_quality(candidate)
            if quality > best_quality:
                chosen, best_quality = candidate, quality
            if quality >= floor:
                return candidate
        return chosen

    def range_equity(self, seat):
        opponents = [i for i in self.live_seats() if i != seat]
        key = (
            seat,
            tuple(self.seats[seat]["cards"]),
            tuple(self.community),
            tuple((i, round(self.range_floor[i], 2), round(self.line_strength[i], 2)) for i in opponents),
        )
        if key in self.equity_cache:
            return self.equity_cache[key]
        samples = [170, 250, 360, 520][self.street]
        known = set(self.seats[seat]["cards"] + self.community)
        full_deck = [(rank, suit) for suit in SUITS for rank in RANKS]
        remaining = [card for card in full_deck if card not in known]
        board_needed = 5 - len(self.community)
        equity = 0.0
        completed = 0
        for _ in range(samples):
            pool = remaining[:]
            enemy_hands = []
            valid = True
            for opponent in opponents:
                floor = min(0.90, self.range_floor[opponent] + self.line_strength[opponent] * 0.08)
                if len(pool) < 2:
                    valid = False
                    break
                hand = self.sample_range_hand(pool, floor)
                if not hand:
                    valid = False
                    break
                enemy_hands.append(hand)
                pool.remove(hand[0])
                pool.remove(hand[1])
            if not valid or len(pool) < board_needed:
                continue
            board = self.community + random.sample(pool, board_needed)
            own_score = best_hand(self.seats[seat]["cards"] + board)
            scores = [own_score] + [best_hand(hand + board) for hand in enemy_hands]
            top = max(scores)
            if own_score == top:
                equity += 1.0 / sum(score == top for score in scores)
            completed += 1
        result = equity / max(1, completed)
        self.equity_cache[key] = result
        return result

    def preflop_raise_target(self, seat, four_bet=False):
        bounds = self.legal_bounds(seat)
        if not bounds:
            return None
        minimum, maximum = bounds
        limpers = sum(
            1 for i in range(7)
            if i not in (seat, self.big_blind_seat)
            and not self.seats[i]["folded"]
            and self.seats[i]["street_bet"] == self.bb
        )
        if self.raises_this_street == 0 and self.current_bet <= self.bb:
            size = 2.35 if self.position_name(seat) in ("CO", "BTN") else 2.5
            target = int(self.bb * size + limpers * self.bb)
        else:
            in_position = self.position_name(seat) in ("CO", "BTN", "BB")
            multiplier = 3.0 if in_position else 3.5
            if four_bet:
                multiplier = 2.25
            target = int(self.current_bet * multiplier)
        return max(minimum, min(maximum, target))

    def postflop_raise_target(self, seat, equity, bluff=False):
        bounds = self.legal_bounds(seat)
        if not bounds:
            return None
        minimum, maximum = bounds
        pot_after_call = self.pot + self.amount_to_call(seat)
        wet = self.board_wetness()
        if bluff:
            fraction = 0.34 if wet < 0.45 else 0.66
        elif self.street == 3 and equity > 0.86:
            fraction = 1.18
        elif equity > 0.78:
            fraction = 0.78 if wet > 0.45 else 0.58
        else:
            fraction = 0.48 if wet < 0.55 else 0.68
        desired = self.current_bet + max(self.last_full_raise, int(max(self.bb, pot_after_call) * fraction))
        return max(minimum, min(maximum, desired))

    def schedule_bot(self):
        self.bot_time = pygame.time.get_ticks() + random.randint(360, 620)

    def prepare_actor(self):
        if self.actor is None:
            return
        if self.actor == 0:
            self.default_raise()
            self.message += " · 轮到你"
        else:
            self.schedule_bot()

    def bot_preflop_action(self, seat, equity, to_call, pot_odds, bounds):
        quality = self.preflop_quality(self.seats[seat]["cards"])
        position = self.position_name(seat)
        unopened = self.raises_this_street == 0 and self.current_bet <= self.bb
        mix = self.stable_mix(seat, "preflop-main")
        effective_bb = self.effective_stack(seat) / max(1, self.bb)

        if unopened:
            floor = self.opening_floor(seat)
            mix_band = 0.045
            open_frequency = max(0.0, min(1.0, (quality - floor + mix_band) / (2 * mix_band)))
            if quality < floor - mix_band and to_call > 0:
                self.fold(seat)
                return
            if bounds and mix < open_frequency:
                target = self.preflop_raise_target(seat)
                if target is not None:
                    self.raise_to(seat, target)
                    return
            # Solver ranges contain very little open-limping outside the SB.
            if position == "SB" and quality >= floor - 0.075 and mix < 0.38:
                self.check_call(seat)
            elif to_call == 0:
                self.check_call(seat)
            else:
                self.fold(seat)
            return

        facing_raises = max(1, self.raises_this_street)
        call_floor = 0.54 + 0.075 * min(3, facing_raises - 1)
        call_floor += max(0.0, to_call / max(1, self.stack(seat)) - 0.08) * 0.33
        call_floor -= self.position_bonus(seat)
        three_bet_floor = 0.765 + 0.070 * min(2, facing_raises - 1)
        premium = quality >= three_bet_floor
        jam_threshold = 18 if facing_raises >= 2 else 13

        # Equity and pot odds protect suited connectors/pairs that the scalar chart underrates.
        continue_edge = equity - pot_odds
        playable = quality >= call_floor or continue_edge >= 0.055
        if not playable:
            self.fold(seat)
            return

        value_frequency = max(0.0, min(1.0, (quality - three_bet_floor + 0.045) / 0.09))
        bluff_candidate = (
            facing_raises == 1
            and position in ("CO", "BTN", "SB", "BB")
            and 0.47 <= quality < call_floor
            and self.blocker_score(seat) >= 0.12
        )
        bluff_frequency = 0.055 if bluff_candidate else 0.0
        if bounds and (mix < value_frequency or self.stable_mix(seat, "preflop-bluff") < bluff_frequency):
            if effective_bb <= jam_threshold and quality >= 0.72:
                self.raise_to(seat, bounds[1])
                return
            target = self.preflop_raise_target(seat, facing_raises >= 2)
            if target is not None:
                self.raise_to(seat, target)
                return
        self.check_call(seat)

    def bot_postflop_action(self, seat, equity, to_call, pot_odds, bounds):
        opponents = max(1, len(self.live_seats()) - 1)
        fair_share = 1.0 / (opponents + 1)
        relative_strength = equity / max(0.01, fair_share)
        draw = self.draw_strength(self.seats[seat]["cards"], self.community)
        blocker = self.blocker_score(seat)
        position = self.position_bonus(seat)
        wet = self.board_wetness()
        spr = self.effective_stack(seat) / max(1, self.pot)
        aggressor_pressure = 0.0
        if self.last_aggressor is not None and self.last_aggressor != seat:
            aggressor_pressure = self.line_strength[self.last_aggressor] * 0.045
        mix = self.stable_mix(seat, "postflop-main")

        if to_call > 0:
            bet_fraction = to_call / max(1, self.pot - to_call)
            realization_penalty = 0.015 * max(0, opponents - 1) - position * 0.20
            needed = pot_odds + realization_penalty + aggressor_pressure
            semi_bluff_equity = equity + draw * 0.18
            margin = semi_bluff_equity - needed
            # Mixed defence around the indifference point approximates MDF behaviour.
            call_frequency = max(0.0, min(1.0, 0.50 + margin / 0.075))
            if mix > call_frequency:
                self.fold(seat)
                return

            value_raise = relative_strength >= (2.05 if opponents <= 2 else 2.45) or equity >= 0.74
            bluff_raise = (
                opponents <= 2
                and (draw >= 0.22 or blocker >= 0.16)
                and equity < 0.55
                and self.stable_mix(seat, "raise-bluff") < min(0.16, 0.05 + bet_fraction * 0.08)
            )
            if bounds and (value_raise or bluff_raise):
                target = self.postflop_raise_target(seat, equity, bluff_raise)
                if target is not None:
                    if value_raise and equity >= 0.84 and spr <= 1.35:
                        target = bounds[1]
                    self.raise_to(seat, target)
                    return
            self.check_call(seat)
            return

        # Checked to the bot: use a constrained sizing tree and correct bluff/value ratios.
        value_bet = relative_strength >= (1.55 if opponents == 1 else 1.85)
        thin_value = self.street == 3 and opponents == 1 and relative_strength >= 1.28
        bluff_quality = draw + blocker + max(0.0, position * 3.0)
        bluff_frequency = 0.0
        if opponents <= 2 and bluff_quality >= 0.20:
            bluff_frequency = 0.10 if wet < 0.55 else 0.075
        bluff = not value_bet and not thin_value and self.stable_mix(seat, "probe-bluff") < bluff_frequency
        if bounds and (value_bet or thin_value or bluff):
            target = self.postflop_raise_target(seat, equity, bluff)
            if target is not None:
                if value_bet and equity >= 0.88 and spr <= 1.20:
                    target = bounds[1]
                self.raise_to(seat, target)
                return
        self.check_call(seat)

    def bot_action(self):
        seat = self.actor
        if seat is None or seat == 0 or self.hand_over or not self.can_act(seat):
            return
        equity = self.range_equity(seat)
        to_call = self.amount_to_call(seat)
        pot_odds = to_call / max(1, self.pot + to_call)
        bounds = self.legal_bounds(seat)
        if self.street == 0:
            self.bot_preflop_action(seat, equity, to_call, pot_odds, bounds)
        else:
            self.bot_postflop_action(seat, equity, to_call, pot_odds, bounds)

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
        self.app.common_top(CANVAS, "7人 Solver 无限注德州", mouse)
        if self.table is None:
            text(CANVAS, "选择 7 人 Solver 现金桌", 320, 76, 15, GOLD, True, True)
            for i, table in enumerate(HOLDEM_TABLES):
                rect = pygame.Rect(86, 112 + i * 65, 468, 48)
                panel(CANVAS, rect, GOLD, table["color"])
                text(CANVAS, str(i + 1), rect.x + 28, rect.centery, 14, GOLD, True, True)
                text(CANVAS, table["name"], rect.x + 62, rect.y + 7, 12, WHITE, False, True)
                text(CANVAS, f"7人桌 · 小盲 ${table['sb']} · 大盲 ${table['bb']}", rect.x + 62, rect.y + 27, 8, CREAM)
            text(CANVAS, self.message, 320, 323, 9, GOLD, True)
            return

        text(CANVAS, f"{self.table['name']} · Solver模式 · 底池 ${self.pot:,}", 165, 47, 9, CREAM)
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
        self.app.sound.play("deal")
        self.app.sound.play("chips", 80)
        p_nat = bj_natural(self.hands[0])
        d_nat = bj_natural(self.dealer)
        if p_nat or d_nat:
            self.reveal = True
            if p_nat and d_nat:
                self.app.chips += bet
                self.message = "双方 Blackjack，退回下注"
                self.app.record("blackjack", "tie", 0)
            elif p_nat:
                self.app.sound.play("blackjack")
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
        self.app.sound.play("deal", 45)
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
        self.app.sound.play("check", 45)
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
        self.app.sound.play("double")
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
        self.app.sound.play("split")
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
        if len(self.dealer) > 2:
            self.app.sound.play("deal", 50)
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





def main():
    app = CasinoApp()
    running = True
    while running:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        mouse = (mouse_x // SCALE, mouse_y // SCALE)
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
