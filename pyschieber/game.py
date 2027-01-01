# ----------------------------
# Libraries
# ----------------------------

import logging
import random
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass
from typing import (  # Required for Python < 3.9
    Literal,
    TypedDict,
)

import numpy as np

from pyschieber.card import Card
from pyschieber.dealer import Dealer
from pyschieber.helpers.typed_dict import TypedDictPlayer
from pyschieber.rules.count_rules import count_stich, counting_factor
from pyschieber.rules.stich_rules import card_allowed, stich_rules
from pyschieber.rules.trumpf_rules import trumpf_allowed
from pyschieber.stich import (
    PlayedCard,
    PlayedCardsDict,
    Stich,
    StichDict,
    played_cards_dict,
    stich_dict,
)
from pyschieber.team import Team
from pyschieber.trumpf import Trumpf

logger = logging.getLogger(__name__)


# ----------------------------
# Helper TypeDicts
# ----------------------------


class StatusDict(TypedDict):
    stiche: list[StichDict]
    trumpf: Literal[
        "ROSE", "BELL", "ACORN", "SHIELD", "OBE_ABE", "UNDE_UFE", "SCHIEBEN"
    ]
    geschoben: bool
    point_limit: float
    table: list[PlayedCardsDict]
    teams: list[dict[str, int]]


GameEventKind = Literal[
    "game_started",
    "trumpf_chosen",
    "card_played",
    "stich_over",
    "game_over",
    "tournament_over",
]


@dataclass(frozen=True, slots=True)
class GameEvent:
    """Immutable snapshot emitted to an optional live-game observer."""

    kind: GameEventKind
    round_number: int
    players: tuple[tuple[int, str], ...]
    hands: tuple[tuple[Card, ...], ...]
    table: tuple[tuple[int, Card], ...]
    trumpf: Trumpf | None
    geschoben: bool
    scores: tuple[int, int]
    stich_number: int
    stich_winner_id: int | None = None
    last_actor_id: int | None = None
    last_card: Card | None = None


GameObserver = Callable[[GameEvent], None]


# ----------------------------
# Main Class
# ----------------------------


class Game:
    def __init__(
        self,
        teams: list[Team],
        point_limit: float = 1500,
        use_counting_factor: bool = True,
    ) -> None:
        """
        Initializes a new game with the given teams, point limit, and counting factor option.

        Sets up the players, dealer, and game state for a new round of play.

        Args:
            teams (List[Team]): The teams participating in the game.
            point_limit (float, optional): The score required to win the game. Defaults to 1500.
            use_counting_factor (bool, optional): Whether to use the counting factor for scoring. Defaults to True.
        """
        self.teams = teams
        self.point_limit = point_limit
        self.players: list[TypedDictPlayer] = [
            teams[0].players[0],
            teams[1].players[0],
            teams[0].players[1],
            teams[1].players[1],
        ]
        self.dealer: Dealer = Dealer(players=self.players)
        self.geschoben: bool = False
        self.trumpf: Trumpf | None = None
        self.stiche: list[Stich] = []
        self.cards_on_table: list[PlayedCard] = []
        self.use_counting_factor = use_counting_factor
        self._serialized_stiche: list[StichDict] = []
        self._serialized_stiche_source: tuple[int, ...] = ()
        self.illegal_move_count = 0
        self.dealt_hands: tuple[tuple[Card, ...], ...] = ()

    def prepare_deck(
        self,
        benchmark_enabled: bool,
        benchmark_seed: int | float,
        start_player_index: int,
        deal: Sequence[Sequence[Card]] | None = None,
    ) -> None:
        """
        Prepares and shuffles the deck for the game, optionally using benchmarking mode for reproducibility.

        Shuffles and deals cards to players, with an option to rotate the deal based on the starting player and benchmarking settings.

        Args:
            benchmark_enabled (bool): If True, enables benchmarking mode for reproducible shuffling.
            benchmark_seed (float): Seed value for benchmarking mode.
            start_player_index (int): The index of the player to start dealing from.
            deal (Sequence[Sequence[Card]], optional): Exact seat hands to deal.

        Returns:
            None
        """
        if deal is not None:
            self.dealer.deal_cards_from_hands(deal)
        elif not benchmark_enabled:
            self.dealer.shuffle_cards()
            self.dealer.deal_cards()
        elif not (start_player_index % 2):
            random.seed(benchmark_seed)
            self.dealer.shuffle_cards()
            self.dealer.deal_cards()
            # self.dealer.show_deck()
        else:
            random.seed(benchmark_seed)
            self.dealer.shuffle_cards()
            self.dealer.deal_cards_rotated()
            # self.dealer.show_deck()
        self.dealt_hands = tuple(tuple(player.cards) for player in self.players)

    def is_winner(self, whole_rounds: bool) -> bool:
        """Überprüft, ob ein Team die benötigte Siegpunktzahl erreicht.

        Args:
            whole_rounds (bool): Falls eine fixe Anzahl runden gespielt werden, wird kein Gewinner gekührt.

        Returns:
            bool: True = es gibt einen Gewinner.
        """
        return bool(
            (self.teams[0].won(self.point_limit) or self.teams[1].won(self.point_limit))
            and not whole_rounds
        )

    def check_for_matsch(self, matsch_counter: np.ndarray) -> None:
        """
        Checks if a team has won all tricks in a round and awards bonus points accordingly.

        Awards bonus points to the team that wins all nine tricks, factoring in the current trumpf and counting factor.

        Args:
            matsch_counter: A numpy array tracking the number of tricks won by each team.

        Returns:
            None

        Raises:
            ValueError: If self.trumpf is None.
        """
        if self.trumpf is None:
            raise ValueError("trumpf must not be None.")
        if matsch_counter[0, 0] == 9:
            self.teams[0].points += (
                100 * counting_factor[self.trumpf] if self.use_counting_factor else 100
            )

        elif matsch_counter[0, 1] == 9:
            self.teams[1].points += (
                100 * counting_factor[self.trumpf] if self.use_counting_factor else 100
            )

    def define_trumpf(
        self,
        start_player_index: int,
        observer: GameObserver | None = None,
        round_number: int = 1,
    ) -> None:
        """
        Determines and sets the trumpf for the current round, handling the 'schieben' (push) rule if selected.

        Prompts the appropriate player(s) to choose the trumpf and updates the game state accordingly.

        Args:
            start_player_index (int): The index of the player who starts the trumpf selection.
            observer (GameObserver | None, optional): Optional observer for live updates.
            round_number (int, optional): 1-based round number for emitted events.

        Returns:
            None
        """
        is_allowed_trumpf: bool = False
        generator: Generator[Trumpf] = self.players[start_player_index].choose_trumpf(
            geschoben=self.geschoben
        )
        chosen_trumpf: Trumpf = next(generator)
        actor_index = start_player_index
        if chosen_trumpf == Trumpf.SCHIEBEN:
            self.geschoben = True
            self._emit_event(
                observer=observer,
                kind="trumpf_chosen",
                round_number=round_number,
                stich_number=0,
                last_actor_id=self._player_seat_id(start_player_index),
                trumpf_override=Trumpf.SCHIEBEN,
            )
            actor_index = (start_player_index + 2) % 4
            generator = self.players[actor_index].choose_trumpf(
                geschoben=self.geschoben
            )
            chosen_trumpf = next(generator)
            while not is_allowed_trumpf:
                is_allowed_trumpf = trumpf_allowed(
                    chosen_trumpf=chosen_trumpf, geschoben=self.geschoben
                )
                if not is_allowed_trumpf:
                    self.illegal_move_count += 1
                trumpf = generator.send(is_allowed_trumpf)
                chosen_trumpf = chosen_trumpf if trumpf is None else trumpf
        self.trumpf = chosen_trumpf
        self._emit_event(
            observer=observer,
            kind="trumpf_chosen",
            round_number=round_number,
            stich_number=0,
            last_actor_id=self._player_seat_id(actor_index),
        )

    def _player_seat_id(self, index: int) -> int:
        player_id = self.players[index].id
        return index if player_id is None else player_id

    def _emit_event(
        self,
        observer: GameObserver | None,
        kind: GameEventKind,
        round_number: int,
        stich_number: int,
        *,
        stich_winner_id: int | None = None,
        last_actor_id: int | None = None,
        last_card: Card | None = None,
        trumpf_override: Trumpf | None = None,
    ) -> None:
        if observer is None:
            return
        player_ids = {id(player): idx for idx, player in enumerate(self.players)}
        players_snapshot = tuple(
            (self._player_seat_id(idx), str(player.name))
            for idx, player in enumerate(self.players)
        )
        hands_snapshot = tuple(tuple(player.cards) for player in self.players)
        table_snapshot = tuple(
            (
                self._player_seat_id(player_ids[id(played_card.player)]),
                played_card.card,
            )
            for played_card in self.cards_on_table
        )
        event = GameEvent(
            kind=kind,
            round_number=round_number,
            players=players_snapshot,
            hands=hands_snapshot,
            table=table_snapshot,
            trumpf=self.trumpf if trumpf_override is None else trumpf_override,
            geschoben=self.geschoben,
            scores=(self.teams[0].points, self.teams[1].points),
            stich_number=stich_number,
            stich_winner_id=stich_winner_id,
            last_actor_id=last_actor_id,
            last_card=last_card,
        )
        observer(event)

    def get_status(self) -> StatusDict:
        """
        Returns the current status of the game as a dictionary.

        The status includes the list of stiches, the current trumpf, whether 'geschoben' is active, the point limit, the cards on the table, and the points for each team. Raises a ValueError if the trumpf is not set.

        Returns:
            StatusDict: A dictionary containing the current game status.

        Raises:
            ValueError: If self.trumpf is None.
        """
        if self.trumpf is None:
            raise ValueError("trumpf must not be None.")
        stiche_source = tuple(id(stich) for stich in self.stiche)
        if (
            stiche_source[: len(self._serialized_stiche_source)]
            != self._serialized_stiche_source
        ):
            self._serialized_stiche = []
            self._serialized_stiche_source = ()
        new_stiche = self.stiche[len(self._serialized_stiche) :]
        self._serialized_stiche.extend(stich_dict(stich) for stich in new_stiche)
        self._serialized_stiche_source = stiche_source
        assert self.trumpf is not None
        return {
            "stiche": list(self._serialized_stiche),
            "trumpf": self.trumpf.name,  # type: ignore[typeddict-item]
            "geschoben": self.geschoben,
            "point_limit": self.point_limit,
            "table": [
                played_cards_dict(played_card) for played_card in self.cards_on_table
            ],
            "teams": [{"points": team.points} for team in self.teams],
        }

    def play_card(self, table_cards: list[PlayedCard], player: TypedDictPlayer) -> Card:
        """
        Handles the process of a player choosing and playing a card for the current trick.

        Interacts with the player's card selection logic, validates the chosen card, and updates the player's hand.

        Args:
            table_cards (List[PlayedCard]): The cards currently on the table for the trick.
            player (TypedDictPlayer): The player who is making the move.

        Returns:
            Card: The card that was played by the player.
        """
        assert self.trumpf is not None
        cards: list[Card] = [played_card.card for played_card in table_cards]
        is_allowed_card: bool = False
        generator: Generator[Card | None, bool, None] = player.choose_card(
            state=self.get_status()
        )
        chosen_card_opt = next(generator)
        assert chosen_card_opt is not None
        chosen_card: Card = chosen_card_opt
        while not is_allowed_card:
            is_allowed_card = card_allowed(
                table_cards=cards,
                chosen_card=chosen_card,
                hand_cards=player.cards,
                trumpf=self.trumpf,
            )
            if not is_allowed_card:
                self.illegal_move_count += 1
            card = generator.send(is_allowed_card)
            chosen_card = chosen_card if card is None else card
        logger.info(f"Table: {player}:{chosen_card}")
        player.cards.remove(chosen_card)

        return chosen_card

    def play_stich(
        self,
        start_player_index: int,
        observer: GameObserver | None = None,
        round_number: int = 1,
        stich_number: int = 0,
    ) -> Stich:
        """
        Plays a complete trick (stich) starting from the specified player index.

        Each player in turn plays a card, the moves are recorded, and the winner of the trick is determined and returned.

        Args:
            start_player_index (int): The index of the player who starts the trick.
            observer (GameObserver | None, optional): Optional observer for live updates.
            round_number (int, optional): 1-based round number for emitted events.
            stich_number (int, optional): 0-based trick index for emitted events.

        Returns:
            Stich: The completed trick with all played cards and the winner.
        """
        self.cards_on_table = []
        first_card: Card = self.play_card(
            table_cards=self.cards_on_table, player=self.players[start_player_index]
        )
        self.move_made(self.players[start_player_index].id, first_card)
        self.cards_on_table = [
            PlayedCard(player=self.players[start_player_index], card=first_card)
        ]
        self._emit_event(
            observer=observer,
            kind="card_played",
            round_number=round_number,
            stich_number=stich_number,
            last_actor_id=self._player_seat_id(start_player_index),
            last_card=first_card,
        )
        for i in get_player_index(start_index=start_player_index):
            current_player: TypedDictPlayer = self.players[i]
            card = self.play_card(
                table_cards=self.cards_on_table, player=current_player
            )
            self.move_made(current_player.id, card)
            self.cards_on_table.append(PlayedCard(player=current_player, card=card))
            self._emit_event(
                observer=observer,
                kind="card_played",
                round_number=round_number,
                stich_number=stich_number,
                last_actor_id=self._player_seat_id(i),
                last_card=card,
            )
        assert self.trumpf is not None
        stich: Stich = stich_rules[self.trumpf](played_cards=self.cards_on_table)
        return stich

    def move_made(self, player_id: int | None, card: Card) -> None:
        """
        Generates the indices of the next three players in turn order starting from a given index.

        Yields the player indices in the correct sequence for a four-player game.

        Args:
            start_index (int): The index of the player to start from.

        Returns:
            Generator[int, None, None]: A generator yielding the next three player indices.
        """
        if player_id is None:
            raise ValueError("player_id must not be None.")
        status = self.get_status()
        for player in self.players:
            player.move_made(player_id, card, status)

    def stich_over_information(self) -> None:
        """
        Notifies all players that the current trick (stich) is over.

        Calls the stich_over method on each player, passing the current game status as state.
        """
        status = self.get_status()
        for player in self.players:
            player.stich_over(state=status)

    def count_points(self, stich: Stich, last: bool) -> None:
        """
        Calculates and adds points to the appropriate team for a completed trick.

        Determines the team based on the player who won the trick, extracts the played cards, and updates the team's score.

        Args:
            stich: The completed trick, containing the winning player and played cards.
            last: A boolean indicating if this is the last trick of the round.

        Returns:
            None
        """
        stich_player_index: int = self.players.index(stich.player)
        cards: list[Card] = [played_card.card for played_card in stich.played_cards]
        self.add_points(team_index=(stich_player_index % 2), cards=cards, last=last)

    def add_points(self, team_index: int, cards: list[Card], last: bool) -> None:
        """
        Adds points to the specified team based on the cards played in a trick.

        Calculates the points for the trick, applies the counting factor if enabled, and updates the team's score.

        Args:
            team_index (int): The index of the team to add points to.
            cards (List[Card]): The cards played in the trick.
            last (bool): Whether this is the last trick of the round.

        Returns:
            None
        """
        assert self.trumpf is not None
        points = count_stich(cards, self.trumpf, last=last)
        points = (
            points * counting_factor[self.trumpf]
            if self.use_counting_factor
            else points
        )
        self.teams[team_index].points += points

    def reset_point(self) -> None:
        """
        Resets the points for all teams in the game.

        Calls the reset_points method on each team to set their points back to zero.
        """
        for team in self.teams:
            team.reset_points()

    def play(
        self,
        start_player_index: int = 0,
        whole_rounds: bool = False,
        allow_weis: bool = True,
        benchmark_enabled: bool = False,
        benchmark_seed: int | float = 0,
        deal: Sequence[Sequence[Card]] | None = None,
        observer: GameObserver | None = None,
        round_number: int = 1,
    ) -> bool:
        """
        Plays a full round of the game, handling deck preparation, trump selection, and stich rounds.

        Manages the flow of the game from shuffling and dealing cards to determining the winner and updating points.

        Args:
            start_player_index (int, optional): Index of the player to start the round. Defaults to 0.
            whole_rounds (bool, optional): If True, plays a fixed number of rounds without declaring a winner. Defaults to False.
            allow_weis (bool, optional): If True, allows 'Weis' declarations. Defaults to True.
            benchmark_enabled (bool, optional): If True, enables benchmarking mode for reproducible results. Defaults to False.
            benchmark_seed (float, optional): Seed value for benchmarking mode. Defaults to 0.
            deal (Sequence[Sequence[Card]], optional): Exact seat hands to deal.
            observer (GameObserver | None, optional): Optional observer for live updates.
            round_number (int, optional): 1-based round number for emitted events.

        Returns:
            bool: True if a team wins during the round, False otherwise.
        """
        logger.debug("Weis enabled: %s", allow_weis)
        # Deck mischen und Karten verteilen
        self.prepare_deck(
            benchmark_enabled,
            benchmark_seed,
            start_player_index,
            deal,
        )
        self._emit_event(
            observer=observer,
            kind="game_started",
            round_number=round_number,
            stich_number=0,
            last_actor_id=self._player_seat_id(start_player_index),
        )

        # Spieler auffordern, Trumpf zu bestimmen.
        self.define_trumpf(
            start_player_index=start_player_index,
            observer=observer,
            round_number=round_number,
        )
        assert self.trumpf is not None
        logger.info(f"Chosen Trumpf: {self.trumpf.name} \n")

        # Matsch zurücksetzen
        matsch_counter = np.zeros((1, 2))

        # Spielrunde durchführen
        for i in range(9):
            stich: Stich = self.play_stich(
                start_player_index,
                observer=observer,
                round_number=round_number,
                stich_number=i,
            )
            self.count_points(stich, last=(i == 8))
            logger.info(f"\nStich: {stich.player} \n")
            logger.info(f"{'-' * 180}{self.trumpf}\n")
            start_player_index = self.players.index(stich.player)
            self.stiche.append(stich)
            self.stich_over_information()
            winner_id = self._player_seat_id(start_player_index)
            assert stich.player.id is not None
            matsch_counter[0, stich.player.id % 2] += 1
            self._emit_event(
                observer=observer,
                kind="stich_over",
                round_number=round_number,
                stich_number=i,
                stich_winner_id=winner_id,
            )
            if self.is_winner(whole_rounds):
                self._emit_event(
                    observer=observer,
                    kind="game_over",
                    round_number=round_number,
                    stich_number=i,
                    stich_winner_id=winner_id,
                )
                return True

        # Auf Matsch prüfen
        self.check_for_matsch(matsch_counter)
        self._emit_event(
            observer=observer,
            kind="game_over",
            round_number=round_number,
            stich_number=8,
            stich_winner_id=self._player_seat_id(start_player_index),
        )
        return bool(self.is_winner(whole_rounds))


def get_player_index(start_index: int) -> Generator[int, None, None]:
    """
    Generates the indices of the next three players in turn order starting from a given index.

    Yields the player indices in the correct sequence for a four-player game.

    Args:
        start_index (int): The index of the player to start from.

    Returns:
        Generator[int, None, None]: A generator yielding the next three player indices.
    """
    for i in range(1, 4):
        yield (i + start_index) % 4


def main() -> None:
    print("This file cannot be run by itself.")


if __name__ == "__main__":
    main()
