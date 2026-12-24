"""Game directories and trusted, serializable game classes."""

GAMES = (
    ("tui-game", "moonfin.py"),
    ("tui-game-3-eclipse", "eclipse.py"),
    ("tui-game-2-car-racing", "sunshift.py"),
    ("tui-game-6-shadow-blade", "shadow_blade.py"),
    ("tui-game-8-moonshot", "moonshot.py"),
    ("tui-game-9-skyhook", "skyhook.py"),
    ("tui-game-10-black-rain", "black_rain.py"),
    ("tui-game-11-backspace", "backspace.py"),
    ("tui-game-12-bungeoppang", "bungeoppang.py"),
    ("tui-game-13-pcbang", "pcbang.py"),
)
NAMES = (
    "MOONFIN",
    "ECLIPSE",
    "SUNSHIFT",
    "SHADOW BLADE",
    "MOONSHOT",
    "SKYHOOK",
    "BLACK RAIN",
    "BACKSPACE",
    "눈꽃 붕어빵",
    "별밤 PC방",
)
LABELS = (
    ("60초 낚시", "60s fishing"),
    ("수호신 연전", "Boss rush"),
    ("고속 레이스", "Racing"),
    ("검술 대결", "Duel"),
    ("홈런 대결", "Baseball"),
    ("공중 곡예", "Swing"),
    ("빗속 사냥", "Hunt"),
    ("영역 전투", "Territory"),
    ("겨울 장사", "Bakery"),
    ("PC방 경영", "PC cafe"),
)

CLASSES = {
    "sunshift": "screens.Game race.Records race.Car race.Race tour.Progress tour.TourSave tour.Tour",
    "shadow_blade": "stage.Game duel.Duel duel.Particle duel.Form road.Journey",
    "moonshot": "derby.Game derby.Pitch derby.Result derby.Records league.Season league.Checkpoint",
    "skyhook": "stage.Game flight.Flight flight.Ring expedition.Expedition",
    "black_rain": "night.Night night.Record route.Mission shapes.Body storm.Storm",
    "backspace": "engine.Game engine.Enemy engine.Effect campaign.Campaign",
    "bungeoppang": "stall.Game stall.Order stall.Ledger stall.Cake winter.Winter",
    "pcbang": "club.Club club.Ledger club.Party club.Visit season.Season",
}
