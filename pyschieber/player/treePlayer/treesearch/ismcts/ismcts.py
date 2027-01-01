# original source: https://github.com/google-deepmind/open_spiel/blob/master/open_spiel/python/algorithms/ismcts.py

# Copyright 2019 DeepMind Technologies Limited
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""An implementation of Information Set Monte Carlo Tree Search (IS-MCTS).

See Cowling, Powley, and Whitehouse 2011.
https://ieeexplore.ieee.org/document/6203567
"""

import copy
import enum
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np
from numpy.typing import NDArray

from pyschieber.card import Card
from pyschieber.player.treePlayer.treesearch.ismcts.card_distribution import (
    CardDistributionSolver,
)
from pyschieber.player.treePlayer.treesearch.ismcts.evaluator import Evaluator
from pyschieber.player.treePlayer.treesearch.ismcts.game_state import GameState

UNLIMITED_NUM_WORLD_SAMPLES: int = -1
UNEXPANDED_VISIT_COUNT: int = -1
TIE_TOLERANCE: float = 1e-5

type InformationStateKey = tuple[int, object]


class _InvalidAction:
    """Unique sentinel — never a real item."""

    __slots__ = ()


class ISMCTSFinalPolicyType(enum.Enum):
    """A enumeration class for final ISMCTS policy type.

    Args:
        enum (Enum):
    """

    NORMALIZED_VISITED_COUNT = 1
    MAX_VISIT_COUNT = 2
    MAX_VALUE = 3


class ChildSelectionPolicy(enum.Enum):
    """A enumeration class for children selection in ISMCTS.

    UCT - Upper Confidence bounds applied to Trees
    classic MCTS selection rule.

    PUCT - Predictor + UTC
    Adds a prior probability for each action from heuristic.

    Args:
        enum (Enum): selection formulas for child node.
    """

    UCT = 1
    PUCT = 2


def _run_fixed_world_policy(
    bot: "ISMCTSBot",
    world: GameState,
    budget: int,
    seed: int,
) -> list[tuple[Card, float]]:
    """Run one fixed-world IS-MCTS policy in a worker process."""
    worker_bot = copy.deepcopy(bot)
    worker_bot._root_worlds = None
    worker_bot._world_workers = 1
    worker_bot._max_simulations = budget
    worker_bot._random_state = np.random.RandomState(seed)
    if hasattr(worker_bot._evaluator, "_random_state"):
        worker_bot._evaluator._random_state = np.random.RandomState(seed)
    worker_bot.reset()
    return worker_bot.run_search(world, fixed_world=True)


class ChildInfo:
    """
    Child node information for the search tree with visit statistics and prior probability.

    This constructor stores the number of visits, accumulated return, and
    prior probability associated with the child node.

    Args:
        visits: The number of times this child node has been visited.
        return_sum: The accumulated return value for this child node.
        prior: The prior probability assigned to this child node.
    """

    def __init__(self, visits: int, return_sum: float, prior: float) -> None:
        self.visits: int = visits
        self.return_sum: float = return_sum
        self.prior: float = prior

    def value(self) -> float:
        """Compute the mean return value for this child node.

        This method divides the accumulated return by the number of visits
        to obtain the average payoff observed for this child.

        Returns:
            float: The average return value over all visits to this child node.
        """
        return self.return_sum / self.visits


class ISMCTSNode:
    """
    Node data structure for the search tree.
    Initialize an IS-MCTS node with empty statistics and priors.


    This constructor prepares containers for child visit statistics and
    prior probabilities used during tree search.

    The action (card to play) is represented by an integer (action ID).
    i.e. possible actions are represented in a list and the integer
    points to the action in the list.

    """

    def __init__(self) -> None:
        self.child_info: dict[Card, ChildInfo] = {}
        self.total_visits: int = 0
        self.prior_map: dict[Card, float] = {}


class ISMCTSBot:
    """Create an ISMCTS-based bot configured for a specific game and evaluator.

    This bot runs Information Set Monte Carlo Tree Search to select actions
    using a configurable number of simulations and child selection policy.

    Args:
        evaluator: The evaluation object providing priors and value estimates.
        uct_c: The exploration constant used in the tree policy. For MCTS usuall sqrt(2).
            For ISMCTS usually 0.7. However, here we do not use 0 loss and 1 win but points -> 257 * 0.7
        max_simulations: The maximum number of simulations to run per move.
        max_world_samples: The maximum number of root determinizations to cache.
        random_state: Optional numpy random state for reproducibility.
        final_policy_type: How to derive the final action policy from the tree.
        allow_inconsistent_action_sets: Whether to tolerate differing legal action sets across determinizations.
        child_selection_policy: The strategy used to score and select child actions during search.
        root_worlds: Optional fixed determinizations and posterior probabilities.
        world_workers: Maximum number of CPU processes used for fixed worlds.

    Adapted from the C++ implementation.
    """

    def __init__(
        self,
        evaluator: Evaluator,
        max_simulations: int,
        informationset: CardDistributionSolver,
        uct_c: float = 180,
        max_world_samples: int = UNLIMITED_NUM_WORLD_SAMPLES,
        random_state: np.random.RandomState | None = None,
        final_policy_type: ISMCTSFinalPolicyType = ISMCTSFinalPolicyType.MAX_VISIT_COUNT,
        allow_inconsistent_action_sets: bool = False,
        child_selection_policy: ChildSelectionPolicy = ChildSelectionPolicy.UCT,
        use_string: bool = False,
        root_worlds: list[tuple[float, GameState]] | None = None,
        world_workers: int = 1,
    ) -> None:

        if world_workers < 1:
            raise ValueError("world_workers must be at least 1.")
        self._evaluator = evaluator
        self._uct_c = uct_c
        self._max_simulations = max_simulations
        self._max_world_samples = max_world_samples
        self._final_policy_type = final_policy_type
        self._allow_inconsistent_action_sets = allow_inconsistent_action_sets
        self._nodes: dict[InformationStateKey, ISMCTSNode] = {}
        self._node_pool: list[ISMCTSNode] = []
        self._root_samples: list[GameState] = []
        self._random_state: np.random.RandomState = (
            random_state or np.random.RandomState()
        )
        self._child_selection_policy = child_selection_policy
        self.informationset = informationset
        self._use_string = use_string
        self._root_worlds = root_worlds
        self._world_workers = world_workers

    def random_number(self) -> float:
        """Generate a single random floating-point number from the internal RNG.

        This method delegates to the bot's configured NumPy random state to
        produce a uniformly distributed value in the half-open interval [0.0, 1.0).

        Returns:
            float: A uniformly distributed random number in the range [0.0, 1.0).
        """
        return self._random_state.uniform()

    def reset(self) -> None:
        """Clear all internal IS-MCTS search state for a fresh search.

        This method discards any previously stored tree nodes, node pool
        entries, and cached root samples so that subsequent searches start
        from an empty tree.

        """
        self._nodes = {}
        self._node_pool = []
        self._root_samples = []

    def get_state_key(self, state: GameState) -> InformationStateKey:
        """Return a key representing the current information state.

        Args:
            state (GameState): The game state from which to derive the key.

        Returns:
            tuple: Current player index and information-state key.
        """
        if self._use_string:
            return state.current_player(), state.information_state_string()
        return state.current_player(), state.information_state_tuple()

    def normalized_visited_policy(self, node: ISMCTSNode) -> list[tuple[Card, float]]:
        """Compute a probability distribution proportional to visit counts.

        This policy assigns each action a probability equal to its visit
        count divided by the total number of visits at the node.

        Args:
            state (SearchState): The current game state associated with the node.
            node (ISMCTSNode): The ISMCTS node whose child visit statistics define the policy.

        Returns:
            list[tuple[Card, float]]: policy - A list of (action, probability) pairs representing a normalized
            distribution over the node's child actions.
        """
        assert node.total_visits > 0
        total_visits = node.total_visits
        return [
            (action, child.visits / total_visits)
            for action, child in node.child_info.items()
        ]

    def max_visit_policy(self, node: ISMCTSNode) -> list[tuple[Card, float]]:
        """Compute a policy that selects actions with the highest visit count.

        This policy assigns equal probability to all actions that share the
        maximum number of visits and zero probability to all other actions.

        Args:
            node (ISMCTSNode): The node whose child visit statistics define the policy.

        Returns:
            list[tuple[Card, float]]: policy - A list of (action, probability) pairs where
            actions with the highest visit count share the probability mass.
        """
        assert node.total_visits > 0
        max_visits = -float("inf")
        count = 0
        for child in node.child_info.values():
            if child.visits == max_visits:
                count += 1
            elif child.visits > max_visits:
                max_visits = child.visits
                count = 1
        return [
            (action, 1.0 / count if child.visits == max_visits else 0.0)
            for action, child in node.child_info.items()
        ]

    def max_value_policy(self, node: ISMCTSNode) -> list[tuple[Card, float]]:
        """Compute a policy that selects actions with the highest estimated value.

        This policy assigns equal probability to all actions whose mean return
        matches the maximum value at the node and zero probability to all others.

        Args:
            node (ISMCTSNode): The node whose child value statistics define the policy.

        Returns:
            list[tuple[Card, float]]: A list of (action, probability) pairs where
            actions with the highest value share the probability mass.
        """
        assert node.total_visits > 0
        max_value = -float("inf")
        count = 0
        for child in node.child_info.values():
            if child.value() == max_value:
                count += 1
            elif child.value() > max_value:
                max_value = child.value()
                count = 1
        return [
            (action, 1.0 / count if child.value() == max_value else 0.0)
            for action, child in node.child_info.items()
        ]

    def _compute_base_policy(self, node: ISMCTSNode) -> list[tuple[Card, float]]:
        """Compute the base policy from the node according to the configured final policy type.

        This method selects and applies the appropriate policy computation
        method based on the current final policy configuration.

        Args:
            node (ISMCTSNode): The ISMCTS node whose statistics define the base policy.

        Raises:
            ValueError: An unexpected policy is received. Error risen because no policy can be constructed.

        Returns:
            list[tuple[Card, float]]: policy - A list of (action, probability) pairs representing the base policy.
        """
        if self._final_policy_type == ISMCTSFinalPolicyType.NORMALIZED_VISITED_COUNT:
            return self.normalized_visited_policy(node)
        elif self._final_policy_type == ISMCTSFinalPolicyType.MAX_VISIT_COUNT:
            return self.max_visit_policy(node)
        elif self._final_policy_type == ISMCTSFinalPolicyType.MAX_VALUE:
            return self.max_value_policy(node)
        else:
            raise ValueError("An undefined policy was received.")

    def _pad_policy_with_unexpanded_actions(
        self,
        state: GameState,
        node: ISMCTSNode,
        policy: list[tuple[Card, float]],
        legal_actions: list[Card] | None = None,
    ) -> list[tuple[Card, float]]:
        """Extend the policy to include all legal actions with zero probability if needed.

        This ensures that every legal action in the state appears in the policy,
        assigning zero probability to actions that have not been expanded.

        Args:
            state (GameState): The game state whose legal actions must be covered by the policy.
            node (ISMCTSNode): The ISMCTS node associated with the state.
            policy (list[tuple[Card, float]]): The already computed base policy to extend.
            legal_actions (list[Card] | None): Legal actions already computed for
                the state, or None to compute them again.

        Returns:
            list[tuple[Card, float]]: The extended policy including missing legal actions with zero probability.
        """
        if legal_actions is None:
            legal_actions = state.legal_actions()
        if len(policy) < len(legal_actions):
            policy.extend(
                (action, 0.0)
                for action in legal_actions
                if action not in node.child_info
            )
        return policy

    def get_final_policy(
        self,
        state: GameState,
        node: ISMCTSNode,
        legal_actions: list[Card] | None = None,
    ) -> list[tuple[Card, float]]:
        """Compute the final action policy for a state and its corresponding search node.

        This method derives a base policy from the node statistics and then
        ensures that all legal actions in the given state are represented by
        padding with zero-probability entries for unexpanded actions.

        Args:
            state (GameState): The current game state whose legal actions define the policy support.
            node (ISMCTSNode): The search node whose visit and value statistics form the base policy.
            legal_actions (list[Card] | None): Legal actions already computed for
                the state, or None to compute them when padding the policy.

        Returns:
            list[tuple[Card, float]]: A list of (action, probability) pairs representing the final policy.
        """
        assert node

        policy = self._compute_base_policy(node)
        policy = self._pad_policy_with_unexpanded_actions(
            state, node, policy, legal_actions
        )
        return policy

    def resample_from_infostate(self, state: GameState) -> GameState:
        """Resample a determinizated state consistent with the current information state.

        Args:
            state (SearchState): The game state whose information state is used as
                the basis for generating a new determinizated state.

        Returns:
            SearchState: A newly sampled state compatible with the current player's
            information state in the provided `state`.
        """
        return state.resample_from_infostate(self.informationset)

    def sample_root_state(self, state: GameState) -> GameState:
        """Sample or reuse a root determinizated state for the current information state.

        This method manages a cache of previously resampled root states up to
        a configured limit and returns either a new resample or a cloned cached state.

        Args:
            state (SearchState): The original game state whose information state
                defines the root determinizations to be sampled or reused.

        Raises:
            pyspiel.SpielError: If an unexpected number of cached world samples is
                encountered relative to the configured maximum.

        Returns:
            SearchState: A determinizated root state consistent with the given
            state's information state, either newly resampled or cloned from cache.
        """
        if self._max_world_samples == UNLIMITED_NUM_WORLD_SAMPLES:
            return self.resample_from_infostate(state).clone()
        elif len(self._root_samples) < self._max_world_samples:
            self._root_samples.append(self.resample_from_infostate(state))
            return self._root_samples[-1].clone()
        elif len(self._root_samples) == self._max_world_samples:
            idx = self._random_state.randint(len(self._root_samples))
            return self._root_samples[idx].clone()
        else:
            raise ValueError("Case not handled (badly set max_world_samples..?)")

    def create_new_node(self, state: GameState) -> ISMCTSNode:
        """Create and register a new search node for the given information state.

        This method allocates a fresh ISMCTSNode, initializes its visit count,
        and stores it in the node mapping keyed by the state's information key.

        Args:
            state (SearchState): The game state for which to create a node.

        Returns:
            ISMCTSNode: The newly created node associated with the given state.
        """
        return self._create_node(self.get_state_key(state))

    def _create_node(self, infostate_key: InformationStateKey) -> ISMCTSNode:
        """Create and register a node for an already-computed information key."""
        self._node_pool.append(ISMCTSNode())
        node = self._node_pool[-1]
        self._nodes[infostate_key] = node
        node.total_visits = UNEXPANDED_VISIT_COUNT
        return node

    def lookup_node(self, state: GameState) -> ISMCTSNode | None:
        """Retrieve the search node corresponding to the given game state if it exists.

        This method looks up the internal node mapping using the state's
        information key and returns the associated ISMCTS node, or None if no node has been created.

        Args:
            state (SearchState): The game state whose associated node is being requested.

        Returns:
            ISMCTSNode | None: The node associated with the state's information key,
            or None if the state has not yet been added to the search tree.
        """
        return self._nodes.get(self.get_state_key(state))

    def lookup_or_create_node(self, state: GameState) -> ISMCTSNode:
        """Return the existing node for the state or create a new one if needed.

        This method looks up the node associated with the given state and, if no
        node is found, creates and registers a new search node for that state.

        Args:
            state (SearchState): The game state whose search node is requested.

        Returns:
            ISMCTSNode: The existing or newly created node corresponding to the state.
        """
        infostate_key = self.get_state_key(state)
        node = self._nodes.get(infostate_key)
        return node if node is not None else self._create_node(infostate_key)

    def filter_illegals(
        self, node: ISMCTSNode, legal_actions: list[Card]
    ) -> ISMCTSNode:
        """Create a filtered copy of a node containing only legal child actions.

        This method removes any child entries whose actions are not present in
        the provided legal action set and adjusts the visit count accordingly.

        Args:
            node (ISMCTSNode): The original node to filter.
            legal_actions (list[int]): The list of actions that are legal in the current state.

        Returns:
            ISMCTSNode: A new node instance that includes only legal actions and updated visit counts.
        """
        new_node = copy.deepcopy(node)
        for action, child in node.child_info.items():
            if action not in legal_actions:
                new_node.total_visits -= child.visits
                del new_node.child_info[action]
        return new_node

    def repopulate_prior_map_inconsistent_action_sets(
        self, state: GameState, node: ISMCTSNode
    ) -> None:
        """Rebuild and normalize a node's prior map when legal action sets differ.

        This method updates the node's prior probabilities to include priors for
        newly legal actions and renormalizes all priors to form a valid distribution.

        Args:
            state (GameState): The game state providing the current action priors.
            node (ISMCTSNode): The node whose prior map will be updated and normalized.
        """
        new_prior_map = node.prior_map.copy()
        for action, prob in self._evaluator.prior(state):
            if action not in new_prior_map:
                new_prior_map[action] = prob
        # now, normalize
        sum_probs = sum(new_prior_map.values())
        for action, prob in new_prior_map.items():
            new_prior_map[action] = prob / sum_probs
        node.prior_map = new_prior_map

    def expand_if_necessary(
        self, state: GameState, node: ISMCTSNode, action: Card
    ) -> None:
        """Ensure that a child entry exists for the given action at the node.

        This method adds a new child for the action if it is missing, optionally
        updating the node's prior map first when legal action sets are inconsistent.

        Args:
            state (GameState): The current game state used to refresh priors if needed.
            node (ISMCTSNode): The search node at which the child action may be expanded.
            action (Card): The action identifier that should be present in the node's children.
        """
        if action not in node.child_info:
            if self._allow_inconsistent_action_sets and action not in node.prior_map:
                # This can happen if the prior map was populated from a state that had
                # a different legal action set than the current state.
                self.repopulate_prior_map_inconsistent_action_sets(state, node)
            node.child_info[action] = ChildInfo(0, 0.0, node.prior_map[action])

    def _action_value(self, node: ISMCTSNode, child: ChildInfo) -> float:
        """Compute the selection value of a child according to the configured policy.

        This method combines the child's mean return with an exploration bonus
        derived from either the UCT or PUCT formula to score the action.

        Args:
            node (ISMCTSNode): The parent node providing aggregate visit statistics.
            child (ChildInfo): The child entry containing per-action statistics and priors.

        Raises:
            pyspiel.SpielError: If the configured child selection policy is unrecognized.

        Returns:
            float: The computed selection value for the child action.
        """
        assert child.visits > 0
        action_value = child.value()
        if self._child_selection_policy == ChildSelectionPolicy.UCT:
            action_value += self._uct_c * np.sqrt(
                np.log(node.total_visits) / child.visits
            )
        elif self._child_selection_policy == ChildSelectionPolicy.PUCT:
            action_value += (
                self._uct_c
                * child.prior
                * np.sqrt(node.total_visits)
                / (1 + child.visits)
            )
        else:
            raise ValueError("Child selection policy unrecognized.")
        return float(action_value)

    def _select_candidate_actions(self, node: ISMCTSNode) -> list[Card]:
        """Identify the set of child actions that are effectively tied for best.

        This method scores each child using the configured selection policy and
        returns all actions whose score lies within a small tolerance of the maximum.

        Args:
            node (ISMCTSNode): The node whose child actions are being evaluated.

        Returns:
            list[Card]: A list of action identifiers that form the candidate set.
        """
        scored_actions = [
            (action, self._action_value(node, child))
            for action, child in node.child_info.items()
        ]
        max_action_value = max(value for _, value in scored_actions)

        candidates: list[Card] = [
            action
            for action, value in scored_actions
            if value > max_action_value - TIE_TOLERANCE
        ]
        return candidates

    def select_action(self, node: ISMCTSNode) -> Card:
        """Sample an action from the candidate set produced by the tree policy.

        This method selects one of the best-scoring child actions according to
        the configured child selection policy, breaking ties uniformly at random.

        Args:
            node (ISMCTSNode): The node whose child actions are being considered.

        Returns:
            Card: The chosen action identifier from the candidate action set.
        """
        candidates = self._select_candidate_actions(node)
        assert len(candidates) >= 1
        return candidates[self._random_state.randint(len(candidates))]

    def select_action_tree_policy(
        self, state: GameState, node: ISMCTSNode, legal_actions: list[Card]
    ) -> Card:
        """Select an action from the tree using the configured child selection policy.

        This method chooses between random expansion and value-based selection
        while optionally handling inconsistent legal action sets by filtering the node.

        Args:
            state (GameState): The current game state from which the selection is made.
            node (ISMCTSNode): The ISMCTS node representing the current information set.
            legal_actions (list[Card]): The list of legal actions available in the current state.

        Returns:
            Card: The chosen action as a Card object.
        """
        if not self._allow_inconsistent_action_sets:
            return self.select_action(node)

        temp_node = self.filter_illegals(node, legal_actions)
        if temp_node.total_visits != 0:
            return self.select_action(temp_node)

        action = legal_actions[
            self._random_state.randint(len(legal_actions))
        ]  # prior? (not my comment)
        self.expand_if_necessary(state, node, action)
        return action

    def check_expand(
        self, node: ISMCTSNode, legal_actions: list[Card]
    ) -> Card | _InvalidAction:
        """Determine whether a new child should be expanded at the given node.

        This method selects an unexpanded legal action for expansion or signals
        that no further expansion is needed when all legal actions are already children.

        Args:
            node (ISMCTSNode): The search node whose children may be expanded.
            legal_actions (list[Card]): The list of actions that are legal in the current state.

        Returns:
            Card: The identifier of an unexpanded legal action to add as a child,
            or pyspiel.INVALID_ACTION (-1) if no expansion should occur.
        """
        if not self._allow_inconsistent_action_sets and len(node.child_info) == len(
            legal_actions
        ):
            return _InvalidAction()
        parsed_actions = list(range(len(legal_actions)))
        self._random_state.shuffle(parsed_actions)
        for action in parsed_actions:
            if legal_actions[action] not in node.child_info:
                return legal_actions[action]

        return _InvalidAction()

    def run_simulation(self, state: GameState) -> NDArray[np.float64]:
        """Recursively simulate a single IS-MCTS rollout from the given game state.

        This method traverses terminal, chance, and decision states, expanding
        nodes as needed, updating visit and return statistics, and finally
        returning the payoff vector for all players.

        Args:
            state (GameState): The current game state from which the rollout
                is simulated.

        Returns:
            list[float]: A list of numeric payoffs corresponding to each player
            at the end of the simulated trajectory.
        """
        if state.is_terminal():
            return state.returns()

        if state.is_chance_node():
            action_list, prob_list = zip(*state.chance_outcomes(), strict=True)
            chance_action = self._random_state.choice(action_list, p=prob_list)
            state.apply_action(chance_action)
            return self.run_simulation(state)

        legal_actions = state.legal_actions()
        current_player = state.current_player()
        node = self.lookup_or_create_node(state)

        assert node

        if node.total_visits == UNEXPANDED_VISIT_COUNT:
            node.total_visits = 0
            for action, prob in self._evaluator.prior(state):
                node.prior_map[action] = prob
            return self._evaluator.evaluate(state)

        chosen_action = self.check_expand(
            node, legal_actions
        )  # add one children at a time?
        if not isinstance(chosen_action, _InvalidAction):
            self.expand_if_necessary(state, node, chosen_action)
        else:
            chosen_action = self.select_action_tree_policy(state, node, legal_actions)

        assert not isinstance(chosen_action, _InvalidAction)

        node.total_visits += 1
        node.child_info[chosen_action].visits += 1
        state.apply_action(chosen_action)
        returns = self.run_simulation(state)
        node.child_info[chosen_action].return_sum += returns[current_player]
        return returns

    def run_search(
        self,
        state: GameState,
        fixed_world: bool = False,
    ) -> list[tuple[Card, float]]:
        """Run multiple IS-MCTS simulations from the given state and derive an action policy.

        This method repeatedly samples root determinizations, calls
        `run_simulation` to update tree statistics, and uses only those updated
        statistics (not the raw return vectors) to construct a final action policy.

        Args:
            state (GameState): The imperfect-information game state for which
                an IS-MCTS-based action policy is computed.
            fixed_world: Reuse the supplied state as the determinizated root
                instead of resampling hidden cards.

        Returns:
            list[tuple[Card, float]]: A list of (action, probability) pairs
            representing the final policy derived from the root node statistics.
        """
        self.reset()
        legal_actions = state.legal_actions()
        assert legal_actions
        if len(legal_actions) == 1:
            return [(legal_actions[0], 1.0)]

        self._root_node = self.create_new_node(state)

        assert self._root_node

        root_infostate_key = self.get_state_key(state)

        for _ in range(self._max_simulations):
            sampled_root_state = (
                state.clone() if fixed_world else self.sample_root_state(state)
            )
            assert root_infostate_key == self.get_state_key(sampled_root_state)
            assert sampled_root_state
            assert sampled_root_state is not state
            self.run_simulation(sampled_root_state)

        if not self._allow_inconsistent_action_sets:
            return self.get_final_policy(state, self._root_node, legal_actions)

        legal_actions = state.legal_actions()
        temp_node = self.filter_illegals(self._root_node, legal_actions)
        assert temp_node.total_visits > 0
        return self.get_final_policy(state, temp_node, legal_actions)

    def step(self, state: GameState) -> Any:
        """Recursively simulate play from the given state and return per-player payoffs.

        This method advances the game through terminal, chance, and decision
        states, updating tree statistics along the way and finally returning
        the resulting payoff vector for all players.

        Args:
            state (GameState): The current game state from which the simulation is executed.

        Returns:
            list[float]: A list of numeric payoffs corresponding to each player
            at the end of the simulated game trajectory.
        """
        if state.is_chance_node():
            raise ValueError("State is a chance node, cannot compute policy.")
        action_list, prob_list = zip(*self.run_search(state), strict=True)
        return self._random_state.choice(action_list, p=prob_list)

    def get_policy(self, state: GameState) -> list[tuple[Card, float]]:
        """Compute an action probability policy for the given game state.

        This method returns a trivial invalid-action policy when the state is a
        chance node, and otherwise delegates to `run_search` to construct an
        IS-MCTS-based policy over the current player's legal actions.

        Args:
            state (GameState): The current game state for which an action
                policy is requested.

        Returns:
            list[tuple[Card, float]]: A list of (action, probability) pairs
            representing the policy for the current player, or a single invalid
            action with probability 1.0 if the state is a chance node.
        """
        if state.is_chance_node():
            raise ValueError("State is a chance node, cannot compute policy.")
        if self._root_worlds is not None:
            probabilities = [probability for probability, _ in self._root_worlds]
            if any(probability < 0.0 for probability in probabilities):
                raise ValueError("World probabilities must not be negative.")
            probability_sum = sum(probabilities)
            if probability_sum <= 0.0:
                raise ValueError("World probabilities must have a positive sum.")

            exact_budgets = [
                probability / probability_sum * self._max_simulations
                for probability in probabilities
            ]
            budgets = [int(exact_budget) for exact_budget in exact_budgets]
            remaining = self._max_simulations - sum(budgets)
            remainder_order = sorted(
                range(len(exact_budgets)),
                key=lambda index: (
                    -(exact_budgets[index] - budgets[index]),
                    index,
                ),
            )
            for index in remainder_order[:remaining]:
                budgets[index] += 1

            weighted_policy: dict[Card, float] = {}
            active_worlds = [
                (probability, world, budget)
                for (probability, world), budget in zip(
                    self._root_worlds,
                    budgets,
                    strict=True,
                )
                if budget > 0
            ]
            if not active_worlds:
                return []

            if self._world_workers == 1:
                original_max_simulations = self._max_simulations
                try:
                    world_policies = []
                    for probability, world, budget in active_worlds:
                        self._max_simulations = budget
                        world_policy = self.run_search(world, fixed_world=True)
                        world_policies.append((probability, world_policy))
                finally:
                    self._max_simulations = original_max_simulations
            else:
                seeds = [
                    int(self._random_state.randint(0, 2**31)) for _ in active_worlds
                ]
                with ProcessPoolExecutor(
                    max_workers=min(self._world_workers, len(active_worlds))
                ) as executor:
                    policies = executor.map(
                        _run_fixed_world_policy,
                        [self] * len(active_worlds),
                        [world for _, world, _ in active_worlds],
                        [budget for _, _, budget in active_worlds],
                        seeds,
                    )
                    world_policies = [
                        (probability, policy)
                        for (probability, _, _), policy in zip(
                            active_worlds,
                            policies,
                            strict=True,
                        )
                    ]

            for probability, world_policy in world_policies:
                weight = probability / probability_sum
                for action, action_probability in world_policy:
                    weighted_policy[action] = (
                        weighted_policy.get(action, 0.0) + weight * action_probability
                    )

            policy_sum = sum(weighted_policy.values())
            if policy_sum <= 0.0:
                return []
            return [
                (action, action_probability / policy_sum)
                for action, action_probability in weighted_policy.items()
            ]
        return self.run_search(state)

    def step_with_policy(
        self, state: GameState
    ) -> tuple[list[tuple[Card, float]], Any]:
        """Compute a policy for the given state and sample an action from it.

        This method first obtains an action-probability policy for the current
        player and then draws a single action according to that distribution.

        Args:
            state (GameState): The current game state for which a policy and
                sampled action are requested.

        Returns:
            tuple[list[tuple[Card, float]], Any]: A tuple containing the list of
            (action, probability) pairs that form the policy and the single
            sampled action drawn from that policy.
        """
        policy = self.get_policy(state)
        action_list, prob_list = zip(*policy, strict=True)
        sampled_action = self._random_state.choice(action_list, p=prob_list)
        return policy, sampled_action


if __name__ == "__main__":
    print("This file cannot be run by itself.")
