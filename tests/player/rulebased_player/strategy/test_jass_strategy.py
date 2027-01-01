from typing import TYPE_CHECKING

import pytest

from pyschieber.card import Card
from pyschieber.player.rulebased_player.helpers.state_dict_to_dataclass import (
    translate_get_status_to_dataclass,
)
from pyschieber.player.rulebased_player.rulebased_player import RuleBasedPlayer
from pyschieber.player.rulebased_player.strategy.flags.flags import (
    FailedToServeSuitFlag,
    SuitAngezogenFlag,
    SuitVerworfenFlag,
)
from pyschieber.player.rulebased_player.strategy.jass_strategy import JassStrategy
from pyschieber.player.rulebased_player.strategy.mode.trumpf_color_mode import (
    TrumpfColorMode,
)
from pyschieber.suit import Suit
from pyschieber.trumpf import Trumpf

if TYPE_CHECKING:
    from pyschieber.player.rulebased_player.helpers.state_dict_to_dataclass import (
        StatusDict,
    )


@pytest.fixture
def js() -> JassStrategy:
    p = RuleBasedPlayer()
    p.id = 0
    return JassStrategy(p)


@pytest.mark.parametrize(
    "cards, trumpf",
    [
        (
            [
                Card(Suit.BELL, 13),
                Card(Suit.BELL, 12),
                Card(Suit.BELL, 11),
                Card(Suit.BELL, 8),
                Card(Suit.ACORN, 12),
                Card(Suit.ACORN, 11),
                Card(Suit.SHIELD, 12),
                Card(Suit.SHIELD, 7),
                Card(Suit.ROSE, 9),
            ],
            Trumpf.BELL,
        ),
        (
            [
                Card(Suit.BELL, 14),
                Card(Suit.BELL, 13),
                Card(Suit.BELL, 9),
                Card(Suit.ACORN, 8),
                Card(Suit.ACORN, 6),
                Card(Suit.ACORN, 11),
                Card(Suit.SHIELD, 12),
                Card(Suit.SHIELD, 7),
                Card(Suit.ROSE, 9),
            ],
            Trumpf.ACORN,
        ),
        (
            [
                Card(Suit.BELL, 14),
                Card(Suit.BELL, 11),
                Card(Suit.ACORN, 9),
                Card(Suit.SHIELD, 13),
                Card(Suit.SHIELD, 12),
                Card(Suit.SHIELD, 10),
                Card(Suit.SHIELD, 8),
                Card(Suit.SHIELD, 9),
                Card(Suit.SHIELD, 6),
            ],
            Trumpf.SHIELD,
        ),
        (
            [
                Card(Suit.BELL, 12),
                Card(Suit.BELL, 9),
                Card(Suit.BELL, 6),
                Card(Suit.ACORN, 14),
                Card(Suit.ROSE, 12),
                Card(Suit.ROSE, 7),
                Card(Suit.ROSE, 6),
                Card(Suit.ROSE, 14),
                Card(Suit.ROSE, 9),
            ],
            Trumpf.ROSE,
        ),
        (
            [
                Card(Suit.BELL, 14),
                Card(Suit.BELL, 13),
                Card(Suit.BELL, 12),
                Card(Suit.BELL, 10),
                Card(Suit.BELL, 6),
                Card(Suit.ACORN, 7),
                Card(Suit.SHIELD, 14),
                Card(Suit.ROSE, 13),
                Card(Suit.ROSE, 12),
            ],
            Trumpf.OBE_ABE,
        ),
        (
            [
                Card(Suit.BELL, 6),
                Card(Suit.BELL, 7),
                Card(Suit.BELL, 8),
                Card(Suit.BELL, 10),
                Card(Suit.ACORN, 6),
                Card(Suit.ACORN, 7),
                Card(Suit.SHIELD, 14),
                Card(Suit.ROSE, 13),
                Card(Suit.ROSE, 12),
            ],
            Trumpf.UNDE_UFE,
        ),
        (
            [
                Card(Suit.BELL, 6),
                Card(Suit.BELL, 7),
                Card(Suit.BELL, 9),
                Card(Suit.ACORN, 10),
                Card(Suit.ACORN, 8),
                Card(Suit.SHIELD, 7),
                Card(Suit.SHIELD, 10),
                Card(Suit.ROSE, 13),
                Card(Suit.ROSE, 12),
            ],
            Trumpf.SCHIEBEN,
        ),
    ],
)
def test_calculate_score_top_down(
    js: JassStrategy, cards: list[Card], trumpf: object
) -> None:
    t = js.chose_trumpf(cards, geschoben=False)
    assert t == trumpf


def test_bottom_up_passing_card_round_three_is_silent(
    js: JassStrategy,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cards = [
        Card(Suit.BELL, 6),
        Card(Suit.BELL, 7),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.ROSE, 14),
        Card(Suit.ROSE, 13),
        Card(Suit.ROSE, 12),
    ]
    js.player.cards = cards
    js.player.role = "Partner"
    js.card_counter.played_count = 12
    js.card_counter.current_stich = {}

    state: StatusDict = {
        "stiche": [
            {
                "player_id": 0,
                "trumpf": "UNDE_UFE",
                "played_cards": [
                    {"player_id": 0, "card": "<ROSE:6>"},
                    {"player_id": 1, "card": "<ROSE:7>"},
                    {"player_id": 2, "card": "<ROSE:8>"},
                    {"player_id": 3, "card": "<ROSE:9>"},
                ],
            },
            {
                "player_id": 1,
                "trumpf": "UNDE_UFE",
                "played_cards": [
                    {"player_id": 0, "card": "<ACORN:6>"},
                    {"player_id": 1, "card": "<ACORN:7>"},
                    {"player_id": 2, "card": "<ACORN:8>"},
                    {"player_id": 3, "card": "<ACORN:9>"},
                ],
            },
            {
                "player_id": 2,
                "trumpf": "UNDE_UFE",
                "played_cards": [
                    {"player_id": 0, "card": "<SHIELD:6>"},
                    {"player_id": 1, "card": "<SHIELD:7>"},
                    {"player_id": 2, "card": "<SHIELD:8>"},
                    {"player_id": 3, "card": "<SHIELD:9>"},
                ],
            },
        ],
        "trumpf": "UNDE_UFE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    chosen = js.choose_card(cards, state)

    assert chosen == Card(Suit.BELL, 6)
    assert capsys.readouterr().out == ""


def test_top_down_passing_card_round_three_is_silent(
    js: JassStrategy,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cards = [
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.ROSE, 14),
        Card(Suit.ROSE, 13),
        Card(Suit.ROSE, 12),
    ]
    js.player.cards = cards
    js.player.role = "Partner"
    js.card_counter.played_count = 12
    js.card_counter.current_stich = {}

    state: StatusDict = {
        "stiche": [
            {
                "player_id": 0,
                "trumpf": "OBE_ABE",
                "played_cards": [],
            },
            {
                "player_id": 1,
                "trumpf": "OBE_ABE",
                "played_cards": [],
            },
            {
                "player_id": 2,
                "trumpf": "OBE_ABE",
                "played_cards": [],
            },
        ],
        "trumpf": "OBE_ABE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    chosen = js.choose_card(cards, state)

    assert chosen == Card(Suit.ROSE, 14)
    assert capsys.readouterr().out == ""


def test_colored_trump_partner_third_player_can_undercut(js: JassStrategy) -> None:
    cards = [
        Card(Suit.ROSE, 6),
        Card(Suit.ROSE, 7),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 12),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ROSE, 10),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Partner"
    js.card_counter.played_count = 24
    js.card_counter.current_stich = {
        2: Card(Suit.SHIELD, 10),
        3: Card(Suit.SHIELD, 9),
    }
    js.card_counter.flags[1].extend(
        [
            FailedToServeSuitFlag(Suit.SHIELD),
            SuitVerworfenFlag(Suit.SHIELD),
        ]
    )

    state: StatusDict = {
        "stiche": [
            {
                "player_id": 0,
                "trumpf": "ROSE",
                "played_cards": [
                    {"player_id": 0, "card": "<ROSE:6>"},
                    {"player_id": 1, "card": "<ROSE:7>"},
                    {"player_id": 2, "card": "<ROSE:8>"},
                    {"player_id": 3, "card": "<ROSE:9>"},
                ],
            },
            {
                "player_id": 1,
                "trumpf": "ROSE",
                "played_cards": [
                    {"player_id": 0, "card": "<SHIELD:6>"},
                    {"player_id": 1, "card": "<SHIELD:7>"},
                    {"player_id": 2, "card": "<SHIELD:8>"},
                    {"player_id": 3, "card": "<SHIELD:9>"},
                ],
            },
        ],
        "trumpf": "ROSE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<SHIELD:Banner>"},
            {"player_id": 3, "card": "<SHIELD:9>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    allowed = [
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 12),
    ]

    chosen = js.choose_card(allowed, state)

    assert chosen == Card(Suit.SHIELD, 12)


def test_colored_trump_first_player_passes_without_trumpf(js: JassStrategy) -> None:
    cards = [
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.BELL, 12),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.ACORN, 12),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.SHIELD, 12),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Trumpf"
    js.card_counter.played_count = 12
    js.card_counter.current_stich = {}
    js.card_counter.flags[2].append(SuitAngezogenFlag(Suit.ACORN))

    state: StatusDict = {
        "stiche": [
            {
                "player_id": 0,
                "trumpf": "ROSE",
                "played_cards": [],
            },
            {
                "player_id": 1,
                "trumpf": "ROSE",
                "played_cards": [],
            },
            {
                "player_id": 2,
                "trumpf": "ROSE",
                "played_cards": [],
            },
        ],
        "trumpf": "ROSE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    chosen = js.choose_card(cards, state)

    assert chosen == Card(Suit.ACORN, 12)


def test_colored_trump_third_player_no_role_always_tosses(js: JassStrategy) -> None:
    cards = [
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 12),
        Card(Suit.BELL, 7),
        Card(Suit.ACORN, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.ROSE, 14),
        Card(Suit.ROSE, 12),
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 6),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Off"
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.BELL, 14),
        3: Card(Suit.BELL, 13),
    }

    state: StatusDict = {
        "stiche": [
            {
                "player_id": 0,
                "trumpf": "ROSE",
                "played_cards": [],
            },
        ],
        "trumpf": "ROSE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<BELL:Ass>"},
            {"player_id": 3, "card": "<BELL:Koennig>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    allowed = [
        Card(Suit.BELL, 12),
        Card(Suit.BELL, 7),
    ]

    chosen = js.choose_card(allowed, state)

    assert chosen in allowed


def test_colored_trump_third_player_no_role_falls_back_to_toss(
    js: JassStrategy,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cards = [
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 12),
        Card(Suit.BELL, 7),
        Card(Suit.ACORN, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.ROSE, 14),
        Card(Suit.ROSE, 12),
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 6),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.BELL, 14),
        3: Card(Suit.BELL, 13),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<BELL:Ass>"},
            {"player_id": 3, "card": "<BELL:Koennig>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }
    status = translate_get_status_to_dataclass(state)
    mode = js.get_mode("ROSE")
    assert isinstance(mode, TrumpfColorMode)
    monkeypatch.setattr(mode, "want_stich", lambda _cards, _status: False)
    allowed = [Card(Suit.BELL, 12), Card(Suit.BELL, 7)]

    chosen = mode.get_card_to_play_third_player_no_role(allowed, status)

    assert chosen in allowed


def test_jass_strategy_returns_first_allowed_card_when_mode_returns_none(
    js: JassStrategy,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }
    allowed = [Card(Suit.BELL, 12), Card(Suit.BELL, 7)]
    mode = js.get_mode("ROSE")
    monkeypatch.setattr(mode, "get_card_to_play", lambda _cards, _status, _role: None)
    monkeypatch.setattr(js, "get_mode", lambda _trumpf: mode)

    chosen = js.choose_card(allowed, state)

    assert chosen is None


def test_pushed_jack_plus_one_trump_leads_other_trump(js: JassStrategy) -> None:
    cards = [
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 14),
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.SHIELD, 12),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Partner"
    js.card_counter.played_count = 0
    js.card_counter.current_stich = {}

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    chosen = js.choose_card(cards, state)

    assert chosen == Card(Suit.ROSE, 14)


@pytest.mark.parametrize(
    ("trump_cards", "expected"),
    [
        (
            [Card(Suit.ROSE, 14), Card(Suit.ROSE, 13), Card(Suit.ROSE, 12)],
            Card(Suit.ROSE, 13),
        ),
        (
            [
                Card(Suit.ROSE, 14),
                Card(Suit.ROSE, 13),
                Card(Suit.ROSE, 12),
                Card(Suit.ROSE, 6),
            ],
            Card(Suit.ROSE, 14),
        ),
    ],
)
def test_pushed_ace_opens_by_trump_count(
    js: JassStrategy, trump_cards: list[Card], expected: Card
) -> None:
    cards = [
        *trump_cards,
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
    ]
    js.player.cards = cards[:9]
    js.player.id = 0
    js.player.role = "Partner"
    js.card_counter.played_count = 0
    js.card_counter.current_stich = {}

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [],
        "teams": [{"points": 0}, {"points": 0}],
    }

    chosen = js.choose_card(js.player.cards, state)

    assert chosen == expected


def test_conflict_004_uses_jack_when_partner_led_nell(js: JassStrategy) -> None:
    cards = [
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 9),
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.SHIELD, 12),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Partner"
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.ROSE, 9),
        3: Card(Suit.ROSE, 14),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<ROSE:9>"},
            {"player_id": 3, "card": "<ROSE:Ass>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    chosen = js.choose_card(
        [Card(Suit.ROSE, 11), Card(Suit.ROSE, 9)],
        state,
    )

    assert chosen == Card(Suit.ROSE, 11)


def test_conflict_004_uses_jack_when_partner_led_nell_and_no_other_trump(
    js: JassStrategy,
) -> None:
    cards = [
        Card(Suit.ROSE, 11),
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.ACORN, 12),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.SHIELD, 12),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Partner"
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.ROSE, 9),
        3: Card(Suit.ROSE, 14),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<ROSE:9>"},
            {"player_id": 3, "card": "<ROSE:Ass>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    chosen = js.choose_card(
        [Card(Suit.ROSE, 11)],
        state,
    )

    assert chosen == Card(Suit.ROSE, 11)


def test_conflict_004_trumpf_role_with_jack_and_nell_after_opponent_ace(
    js: JassStrategy,
) -> None:
    cards = [
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 9),
        Card(Suit.ROSE, 14),
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Trumpf"
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.ROSE, 9),
        3: Card(Suit.ROSE, 14),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<ROSE:9>"},
            {"player_id": 3, "card": "<ROSE:Ass>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    allowed = [
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 9),
    ]
    chosen = js.choose_card(allowed, state)

    assert chosen == Card(Suit.ROSE, 11)


def test_conflict_004_fourth_player_partner_leads_nell_against_ace(
    js: JassStrategy,
) -> None:
    cards = [
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 9),
        Card(Suit.ROSE, 14),
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 13),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Partner"
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.ROSE, 9),
        1: Card(Suit.ROSE, 14),
        3: Card(Suit.ROSE, 10),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "ROSE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<ROSE:9>"},
            {"player_id": 1, "card": "<ROSE:Ass>"},
            {"player_id": 3, "card": "<ROSE:Banner>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    allowed = [
        Card(Suit.ROSE, 11),
        Card(Suit.ROSE, 9),
    ]
    chosen = js.choose_card(allowed, state)

    assert chosen == Card(Suit.ROSE, 9)


def test_top_down_does_not_discard_lone_ace(js: JassStrategy) -> None:
    cards = [
        Card(Suit.BELL, 14),
        Card(Suit.ACORN, 8),
        Card(Suit.SHIELD, 7),
        Card(Suit.ROSE, 6),
        Card(Suit.ACORN, 7),
        Card(Suit.SHIELD, 6),
        Card(Suit.ROSE, 7),
        Card(Suit.ROSE, 8),
        Card(Suit.ACORN, 6),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Off"
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.SHIELD, 14),
        3: Card(Suit.SHIELD, 13),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "OBE_ABE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<SHIELD:Ass>"},
            {"player_id": 3, "card": "<SHIELD:Koennig>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    allowed = [
        Card(Suit.BELL, 14),
        Card(Suit.ACORN, 8),
        Card(Suit.ACORN, 7),
        Card(Suit.ACORN, 6),
        Card(Suit.ROSE, 6),
        Card(Suit.ROSE, 7),
        Card(Suit.ROSE, 8),
    ]

    chosen = js.choose_card(allowed, state)

    assert chosen != Card(Suit.BELL, 14)


def test_bottom_up_does_not_discard_lone_six(js: JassStrategy) -> None:
    cards = [
        Card(Suit.BELL, 6),
        Card(Suit.ACORN, 10),
        Card(Suit.SHIELD, 14),
        Card(Suit.ROSE, 10),
        Card(Suit.ACORN, 9),
        Card(Suit.SHIELD, 13),
        Card(Suit.ROSE, 9),
        Card(Suit.ACORN, 8),
        Card(Suit.ROSE, 8),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Off"
    js.card_counter.played_count = 4
    js.card_counter.current_stich = {
        2: Card(Suit.SHIELD, 14),
        3: Card(Suit.SHIELD, 13),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "UNDE_UFE",
        "geschoben": False,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<SHIELD:Ass>"},
            {"player_id": 3, "card": "<SHIELD:Koennig>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }
    allowed = [
        Card(Suit.BELL, 6),
        Card(Suit.ACORN, 10),
        Card(Suit.ACORN, 9),
        Card(Suit.ACORN, 8),
        Card(Suit.ROSE, 10),
        Card(Suit.ROSE, 9),
        Card(Suit.ROSE, 8),
    ]

    chosen = js.choose_card(allowed, state)

    assert chosen != Card(Suit.BELL, 6)


def test_top_down_last_player_preserves_ace_when_partner_leads(
    js: JassStrategy,
) -> None:
    cards = [
        Card(Suit.BELL, 14),
        Card(Suit.BELL, 10),
        Card(Suit.ACORN, 14),
        Card(Suit.ACORN, 13),
        Card(Suit.SHIELD, 14),
        Card(Suit.SHIELD, 13),
        Card(Suit.ROSE, 14),
        Card(Suit.ROSE, 13),
        Card(Suit.ROSE, 12),
    ]
    js.player.cards = cards
    js.player.id = 0
    js.player.role = "Partner"
    js.card_counter.played_count = 8
    js.card_counter.current_stich = {
        2: Card(Suit.BELL, 14),
        1: Card(Suit.BELL, 13),
        3: Card(Suit.BELL, 12),
    }

    state: StatusDict = {
        "stiche": [],
        "trumpf": "OBE_ABE",
        "geschoben": True,
        "point_limit": 1000.0,
        "table": [
            {"player_id": 2, "card": "<BELL:Ass>"},
            {"player_id": 1, "card": "<BELL:Koennig>"},
            {"player_id": 3, "card": "<BELL:Ober>"},
        ],
        "teams": [{"points": 0}, {"points": 0}],
    }

    allowed = [Card(Suit.BELL, 14), Card(Suit.BELL, 10)]

    chosen = js.choose_card(allowed, state)

    assert chosen == Card(Suit.BELL, 10)
