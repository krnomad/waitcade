"""The four guardians and their three attack cycles."""
from waitcade_i18n import tr
from dataclasses import dataclass


@dataclass(frozen=True)
class Guardian:
    name: str
    title: str
    lesson: str
    accent: int
    night: int
    pattern: tuple


DRAGON = Guardian(tr('천룡'), tr('달을 삼키는 용'), tr('낙뢰는 좌우로, 열풍은 위아래로 피하세요.'),
                  0xFFCB61, 0x333071, (
    ("fire", "storm", "fire", "breath"),
    ("breath", "fire", "storm", "fire"),
    ("storm", "fire", "breath", "storm", "fire"),
))
PHOENIX = Guardian(tr('주작'), tr('태양을 짜는 새'), tr('깃털비는 초록빛 통로 안에서 피하세요.'),
                    0xFF9553, 0x942854, (
    ("rain", "fire", "rain", "fire"),
    ("fire", "breath", "rain", "fire"),
    ("rain", "fire", "breath", "rain", "fire"),
))
TIGER = Guardian(tr('백호'), tr('별을 가르는 발톱'), tr('발톱이 교차하면 위나 아래로 돌진하세요.'),
                 0xBCD6FF, 0x454289, (
    ("claws", "fire", "claws", "fire"),
    ("storm", "fire", "claws", "fire"),
    ("claws", "fire", "storm", "claws", "fire"),
))
TORTOISE = Guardian(tr('현무'), tr('바다를 등에 진 산'), tr('파동이 덮치기 직전 X로 통과하세요.'),
                    0x69FFD4, 0x145573, (
    ("pulse", "fire", "pulse", "fire"),
    ("pulse", "fire", "storm", "fire"),
    ("storm", "pulse", "fire", "pulse", "fire"),
))
ROSTER = (DRAGON, PHOENIX, TIGER, TORTOISE)
