from typing import List, Optional, Dict, Any
from card import Deck, Card
from players.base_player import Player, PlayerActionType
from core.game_context import GameContext, GamePhase, PlayerPosition, PlayerState, PlayerAction
from hand_evaluator import HandEvaluator
from hand_history import HandHistoryManager, PlayerStartState, HandPhase, BettingRound

class GameEngine:
    """
    Simplified game engine that manages poker game flow and creates
    comprehensive GameContext for player decisions.
    """
    
    def __init__(self, small_blind: int = 5, big_blind: int = 10, seed: Optional[int] = None):
        self.small_blind = small_blind
        self.big_blind = big_blind
        
        # Set random seed if provided
        if seed is not None:
            import random
            random.seed(seed)
        self.player_count_id = 0
        self.players: List[Player] = []
        self.deck = Deck()
        self.community_cards: List[Card] = []
        self.pot = 0
        self.current_bet = 0
        self.min_raise = big_blind
        
        self.dealer_position = 0
        self.current_player_index = 0
        self.phase = GamePhase.PRE_FLOP
        self.hand_number = 0
        
        # Hand history tracking
        self.hand_history = HandHistoryManager()
        
        # Track actions in current betting round
        self.current_round_actions: List[PlayerAction] = []
    
    def add_player(self, player: Player):
        """Add a player to the game"""
        if len(self.players) >= 10:
            raise ValueError("Maximum 10 players allowed")
        player.id = self.player_count_id
        self.player_count_id += 1
        self.players.append(player)
    
    def _get_position_name(self, position_index: int, num_players: int) -> str:
        """Get human-readable position name"""
        if num_players == 2:
            return "BTN/SB" if position_index == 0 else "BB"
        else:
            position_names = {
                0: "BTN", 1: "SB", 2: "BB", 3: "UTG", 4: "UTG+1",
                5: "MP", 6: "MP+1", 7: "CO", 8: "HJ", 9: "UTG+2"
            }
            return position_names.get(position_index, f"P{position_index}")
    
    def _set_positions(self):
        """Set player positions relative to dealer"""
        num_players = len(self.players)
        for i, player in enumerate(self.players):
            position_index = (i - self.dealer_position) % num_players
            player.position_index = position_index
            player.position_name = self._get_position_name(position_index, num_players)
    
    def _get_small_blind_index(self) -> int:
        """Get the index of the small blind player"""
        num_players = len(self.players)
        if num_players == 2:
            return self.dealer_position
        else:
            return (self.dealer_position + 1) % num_players
    
    def _get_big_blind_index(self) -> int:
        """Get the index of the big blind player"""
        num_players = len(self.players)
        if num_players == 2:
            return (self.dealer_position + 1) % num_players
        else:
            return (self.dealer_position + 2) % num_players
    
    def _create_game_context(self, current_player: Player) -> GameContext:
        """Create comprehensive game context for player decision"""
        # Create player states
        all_player_states = []
        active_player_states = []
        
        for player in self.players:
            player_state = PlayerState(
                name=player.name,
                id=player.id,
                chips=player.chips,
                current_bet=player.current_bet,
                total_bet_this_hand=player.total_bet_this_hand,
                is_folded=player.is_folded,
                is_all_in=player.is_all_in,
                is_active=player.is_active,
                position_name=player.position_name
            )
            all_player_states.append(player_state)
            
            if player.is_active and not player.is_folded:
                active_player_states.append(player_state)
        
        # Calculate player position
        active_players = [p for p in self.players if p.is_active and not p.is_folded]
        total_active = len(active_players)
        
        # Find current player's position in betting order
        active_players_before = 0
        active_players_after = 0
        position_in_betting_order = 0
        
        # Create betting order for this street (starts with first to act, not current player)
        betting_order = []
        first_to_act_index = self._get_first_to_act_index()
        for i in range(len(self.players)):
            player_index = (first_to_act_index + i) % len(self.players)
            player = self.players[player_index]
            if player.is_active and not player.is_folded:
                betting_order.append(player)
        
        # Find current player's position and calculate active players before/after
        for i, player in enumerate(betting_order):
            if player.id == current_player.id:
                position_in_betting_order = i
                
                # Active players before you = total active players positioned before you in betting order
                active_players_before = i
                
                # Players left to act after you = players after you in betting order
                active_players_after = total_active - i - 1
                break
        
        player_position = PlayerPosition(
            active_players_before=active_players_before,
            active_players_after=active_players_after,
            total_active_players=total_active,
            position_in_betting_order=position_in_betting_order,
            position_name=current_player.position_name
        )
        
        return GameContext(
            hand_number=self.hand_number,
            phase=self.phase,
            pot=self.pot,
            current_bet=self.current_bet,
            min_raise=self.min_raise,
            player_name=current_player.name,
            player_chips=current_player.chips,
            player_hole_cards=current_player.hole_cards.copy(),
            player_current_bet=current_player.current_bet,
            player_position=player_position,
            community_cards=self.community_cards.copy(),
            all_players=all_player_states,
            active_players=active_player_states,
            dealer_position=self.dealer_position,
            actions_this_round=self.current_round_actions.copy(),
            small_blind=self.small_blind,
            big_blind=self.big_blind,
            hand_history_manager=self.hand_history
        )
    
    def start_new_hand(self):
        """Start a new hand"""
        self.hand_number += 1
        
        # Reset game state
        self.deck.reset()
        self.community_cards = []
        self.pot = 0
        self.current_bet = 0
        self.min_raise = self.big_blind
        self.phase = GamePhase.PRE_FLOP
        self.current_round_actions = []
        
        # Reset players for new hand
        for player in self.players:
            player.reset_for_new_hand()
        
        # Set positions
        self._set_positions()
        
        # Initialize hand history tracking
        self._start_hand_logging()
        
        # Post blinds
        self._post_blinds()
        
        # Deal hole cards
        self._deal_hole_cards()
        
        # Set first to act
        self._set_first_to_act()
    
    def _post_blinds(self):
        """Post small and big blinds"""
        if len(self.players) < 2:
            return
        
        sb_index = self._get_small_blind_index()
        bb_index = self._get_big_blind_index()
        
        # Post small blind
        sb_player = self.players[sb_index]
        chips_before_sb = sb_player.chips
        sb_amount = sb_player.place_bet(self.small_blind)
        self.pot += sb_amount
        
        # Log small blind action
        sb_action = PlayerAction(
            player_name=sb_player.name,
            player_id=sb_player.id,
            action=PlayerActionType.PAY_SB,
            amount=sb_amount,
            chips_before=chips_before_sb,
            chips_after=sb_player.chips,
            current_bet_after=sb_player.current_bet,
            player_position=sb_player.position_name
        )
        self.current_round_actions.append(sb_action)
        
        # Post big blind
        bb_player = self.players[bb_index]
        chips_before_bb = bb_player.chips
        bb_amount = bb_player.place_bet(self.big_blind)
        self.pot += bb_amount
        self.current_bet = self.big_blind
        
        # Log big blind action
        bb_action = PlayerAction(
            player_name=bb_player.name,
            player_id=bb_player.id,
            action=PlayerActionType.PAY_BB,
            amount=bb_amount,
            chips_before=chips_before_bb,
            chips_after=bb_player.chips,
            current_bet_after=bb_player.current_bet,
            player_position=bb_player.position_name
        )
        self.current_round_actions.append(bb_action)
    
    def _deal_hole_cards(self):
        """Deal 2 hole cards to each player"""
        for _ in range(2):
            for player in self.players:
                if player.is_active:
                    card = self.deck.deal_card()
                    if card:
                        player.hole_cards.append(card)
    
    def _get_first_to_act_index(self) -> int:
        """Get the index of the first player to act in current betting round"""
        if self.phase == GamePhase.PRE_FLOP:
            # Pre-flop: start with player after big blind
            bb_index = self._get_big_blind_index()
            return (bb_index + 1) % len(self.players)
        else:
            # Post-flop: start with small blind
            return self._get_small_blind_index()
    
    def _set_first_to_act(self):
        """Set the first player to act in current betting round"""
        self.current_player_index = self._get_first_to_act_index()
        self._advance_to_next_active_player()
    
    def _advance_to_next_active_player(self):
        """Move to next active player"""
        start_index = self.current_player_index
        while True:
            player = self.players[self.current_player_index]
            if (player.is_active and not player.is_folded and not player.is_all_in):
                break
            
            self.current_player_index = (self.current_player_index + 1) % len(self.players)
            if self.current_player_index == start_index:
                break
    
    def _deal_community_cards(self, num_cards: int):
        """Deal community cards"""
        for _ in range(num_cards):
            card = self.deck.deal_card()
            if card:
                self.community_cards.append(card)
    
    def _all_remaining_players_all_in_or_folded(self) -> bool:
        """Check if all remaining active players are all-in (except at most one)"""
        active_players = [p for p in self.players if p.is_active and not p.is_folded]
        players_not_all_in = [p for p in active_players if not p.is_all_in]
        
        # If 0 or 1 players are not all-in, then betting should stop
        return len(players_not_all_in) <= 1
    
    def _betting_round(self):
        """Simplified, robust betting round logic"""
        # Reset for new round (except pre-flop where blinds are posted)
        if self.phase != GamePhase.PRE_FLOP:
            for player in self.players:
                player.reset_for_new_round()
            self.current_bet = 0
            self.current_round_actions = []  # Clear actions for new betting round
        
        # Simple approach: track who has acted this round and who needs to act
        players_acted_this_round = set()
        last_aggressor_index = None
        
        # For pre-flop, only mark small blind as having acted initially
        # Big blind should get a chance to act even though they posted the blind
        if self.phase == GamePhase.PRE_FLOP:
            # Only mark small blind as having acted - BB should get to act
            for action in self.current_round_actions:
                if action.action == PlayerActionType.PAY_SB:
                    player_index = next(i for i, p in enumerate(self.players) if p.name == action.player_name)
                    players_acted_this_round.add(player_index)
                # Don't mark BB as having acted - they should get their turn
        
        # Continue until betting is complete
        while True:
            current_player = self.players[self.current_player_index]
            
            # Skip inactive/folded/all-in players
            if not self._player_can_act(current_player):
                self._advance_to_next_player()
                continue
            
            # Check if this player needs to act
            player_needs_to_act = (
                # Player hasn't acted this round yet
                self.current_player_index not in players_acted_this_round or
                # Player needs to match a higher bet
                current_player.current_bet < self.current_bet
            )
            
            if not player_needs_to_act:
                self._advance_to_next_player()
                continue
            
            # Player acts
            action, amount, actual_bet = self._process_player_action(current_player)
            players_acted_this_round.add(self.current_player_index)
            
            # Update betting state based on action
            if action in [PlayerActionType.RAISE, PlayerActionType.ALL_IN]:
                if current_player.current_bet > self.current_bet:
                    # New highest bet - reset who has acted (except this player)
                    self.current_bet = current_player.current_bet
                    last_aggressor_index = self.current_player_index
                    # Everyone else needs to act again (except folded/all-in players)
                    # IMPORTANT: Keep the current player in the acted set since they just acted
                    players_acted_this_round = {self.current_player_index}
            
            self._advance_to_next_player()
            
            # Check if betting round is complete
            if self._is_betting_round_complete(players_acted_this_round):
                break
    
    def _is_betting_round_complete(self, players_acted_this_round: set) -> bool:
        """Check if the betting round is complete"""
        # Get all players still in the hand (not folded, active)
        players_in_hand = []
        players_who_can_act = []
        
        for i, player in enumerate(self.players):
            if player.is_active and not player.is_folded:
                players_in_hand.append(i)
                if self._player_can_act(player):  # Can still make decisions
                    players_who_can_act.append(i)
        
        
        # If only 0 or 1 players are left in the hand, betting is complete
        if len(players_in_hand) <= 1:
            return True
        
        # If only 0 or 1 players can still act, check if all others have acted AND matched the bet
        if len(players_who_can_act) <= 1:
            # All players who can't act anymore must have either:
            # 1. Acted this round and matched the bet, OR
            # 2. Gone all-in this round
            for player_index in players_in_hand:
                if player_index not in players_who_can_act:  # Player can't act (all-in)
                    player = self.players[player_index]
                    if player_index not in players_acted_this_round:
                        return False
            
            # Check if the remaining player who can act has responded to the current bet
            if len(players_who_can_act) == 1:
                remaining_player_index = players_who_can_act[0]
                remaining_player = self.players[remaining_player_index]
                
                # If the remaining player hasn't acted this round, they need to respond
                if remaining_player_index not in players_acted_this_round:
                    return False
                
                # If the remaining player hasn't matched the current bet, they need to act again
                if remaining_player.current_bet < self.current_bet:
                    return False
            
            return True
        
        # Multiple players can still act - check if all have acted and matched the bet
        for player_index in players_who_can_act:
            player = self.players[player_index]
            
            # Player must have acted this round
            if player_index not in players_acted_this_round:
                return False
            
            # Player must have matched the current bet
            if player.current_bet < self.current_bet:
                return False
        
        return True
    
    def _get_players_who_can_act(self) -> set:
        """Get set of player indices who can make decisions (not folded, not all-in, active)"""
        players_who_can_act = set()
        for i, player in enumerate(self.players):
            if self._player_can_act(player):
                players_who_can_act.add(i)
        return players_who_can_act
    
    def _get_players_who_need_to_act_initially(self) -> set:
        """Get players who need to act at the start of a betting round"""
        players_to_act = set()
        for i, player in enumerate(self.players):
            if self._player_can_act(player):
                # For pre-flop, players need to act if they haven't matched the big blind
                # For post-flop, all players who can act need to act initially
                if self.phase == GamePhase.PRE_FLOP:
                    if player.current_bet < self.current_bet:
                        players_to_act.add(i)
                else:
                    players_to_act.add(i)
        return players_to_act
    
    def _player_can_act(self, player: Player) -> bool:
        """Check if a player can make decisions"""
        return player.is_active and not player.is_folded and not player.is_all_in
    
    def _player_needs_to_act(self, player: Player) -> bool:
        """Check if a player needs to act (can act and hasn't matched current bet)"""
        if not self._player_can_act(player):
            return False
        # Player needs to act if they haven't matched the current bet
        return player.current_bet < self.current_bet
    
    def _get_players_who_need_to_respond(self, aggressor_index: int) -> set:
        """Get players who need to respond to a raise/all-in (excluding the aggressor)"""
        players_to_respond = set()
        for i, player in enumerate(self.players):
            if i != aggressor_index and self._player_can_act(player):
                players_to_respond.add(i)
        return players_to_respond
    
    def _advance_to_next_player(self):
        """Move to next player in betting order"""
        self.current_player_index = (self.current_player_index + 1) % len(self.players)
    
    def _process_player_action(self, current_player: Player) -> tuple:
        """Process a player's action and return (action, amount, actual_bet)"""
        # Get player decision using GameContext
        chips_before = current_player.chips
        game_context = self._create_game_context(current_player)
        action, amount = current_player.decide_action(game_context)
        
        # Validate action legality
        amount_to_call = self.current_bet - current_player.current_bet
        
        # Process action
        actual_bet = 0
        if action == PlayerActionType.FOLD:
            current_player.fold()
        elif action == PlayerActionType.CHECK:
            # Can only check if no bet to call
            if amount_to_call > 0:
                # Invalid action - force fold instead
                print(f"WARNING: {current_player.name} tried to check with bet to call. Forcing fold.")
                current_player.fold()
                action = PlayerActionType.FOLD
            # else: No bet placed for valid check
        elif action == PlayerActionType.CALL:
            actual_bet = current_player.place_bet(amount)
            self.pot += actual_bet
        elif action == PlayerActionType.RAISE:
            actual_bet = current_player.place_bet(amount)
            self.pot += actual_bet
            self.min_raise = amount
        elif action == PlayerActionType.ALL_IN:
            actual_bet = current_player.place_bet(amount)
            self.pot += actual_bet
        
        # Record action
        player_action = PlayerAction(
            player_name=current_player.name,
            player_id=current_player.id,
            action=action,
            amount=actual_bet,
            chips_before=chips_before,
            chips_after=current_player.chips,
            current_bet_after=current_player.current_bet,
            player_position=current_player.position_name
        )
        self.current_round_actions.append(player_action)
        
        # Also log to hand history manager
        self.hand_history.add_player_action(
            player_name=current_player.name,
            player_id=current_player.id,
            action=action.value if hasattr(action, 'value') else str(action),
            amount=actual_bet,
            chips_before=chips_before,
            chips_after=current_player.chips,
            current_bet_after=current_player.current_bet,
            pot_after=self.pot,
            current_bet_table=self.current_bet
        )
        
        return action, amount, actual_bet
    
    def _showdown(self):
        """Determine winner and distribute pot"""
        active_players = [p for p in self.players if not p.is_folded and p.is_active]
        
        if len(active_players) == 1:
            winner = active_players[0]
            winner.add_chips(self.pot)
            return [winner]
        
        # Determine winners using hand evaluator
        winners = HandEvaluator.determine_winners(active_players, self.community_cards)
        
        # Log showdown if there are multiple players
        if len(active_players) > 1:
            self._log_showdown(winners)
        
        # Split pot among winners
        pot_share = self.pot // len(winners)
        remainder = self.pot % len(winners)
        
        for i, winner in enumerate(winners):
            share = pot_share + (1 if i < remainder else 0)
            winner.add_chips(share)
        
        return winners
    
    def play_hand(self):
        """Play a complete hand"""
        if len(self.players) < 2:
            return
        
        self.start_new_hand()
        
        # Pre-flop betting
        self.phase = GamePhase.PRE_FLOP
        self._log_betting_round_start()
        # Log blind actions to hand history manager
        self._log_blind_actions()
        self._betting_round()
        self._log_betting_round_end()
        
        # Check if hand continues
        active_players = [p for p in self.players if not p.is_folded and p.is_active]
        if len(active_players) <= 1:
            winners = self._showdown()
            self._log_hand_end()
            self._move_dealer_button()
            return
        
        # Check if all remaining players are all-in - if so, deal all community cards and go to showdown
        if self._all_remaining_players_all_in_or_folded():
            # Deal remaining community cards
            if len(self.community_cards) == 0:
                # Deal flop, turn, and river
                self._deal_community_cards(5)
            elif len(self.community_cards) == 3:
                # Deal turn and river
                self._deal_community_cards(2)
            elif len(self.community_cards) == 4:
                # Deal river
                self._deal_community_cards(1)
            
            # Go directly to showdown
            winners = self._showdown()
            self._log_hand_end()
            self._move_dealer_button()
            return
        
        # Flop
        self.phase = GamePhase.FLOP
        self._deal_community_cards(3)
        self._set_first_to_act()
        self._log_betting_round_start()
        self._betting_round()
        self._log_betting_round_end()
        
        active_players = [p for p in self.players if not p.is_folded and p.is_active]
        if len(active_players) <= 1:
            winners = self._showdown()
            self._log_hand_end()
            self._move_dealer_button()
            return
        
        # Check if all remaining players are all-in after flop
        if self._all_remaining_players_all_in_or_folded():
            # Deal turn and river
            self._deal_community_cards(2)
            # Go directly to showdown
            winners = self._showdown()
            self._log_hand_end()
            self._move_dealer_button()
            return
        
        # Turn
        self.phase = GamePhase.TURN
        self._deal_community_cards(1)
        self._set_first_to_act()
        self._log_betting_round_start()
        self._betting_round()
        self._log_betting_round_end()
        
        active_players = [p for p in self.players if not p.is_folded and p.is_active]
        if len(active_players) <= 1:
            winners = self._showdown()
            self._log_hand_end()
            self._move_dealer_button()
            return
        
        # Check if all remaining players are all-in after turn
        if self._all_remaining_players_all_in_or_folded():
            # Deal river
            self._deal_community_cards(1)
            # Go directly to showdown
            winners = self._showdown()
            self._log_hand_end()
            self._move_dealer_button()
            return
        
        # River
        self.phase = GamePhase.RIVER
        self._deal_community_cards(1)
        self._set_first_to_act()
        self._log_betting_round_start()
        self._betting_round()
        self._log_betting_round_end()
        
        # Final showdown
        winners = self._showdown()
        self._log_hand_end()
        self._move_dealer_button()
    
    def _move_dealer_button(self):
        """Move dealer button to next player"""
        self.dealer_position = (self.dealer_position + 1) % len(self.players)
    
    def _start_hand_logging(self):
        """Initialize hand history logging for the current hand"""
        # Create player start states
        players_start_state = []
        for player in self.players:
            if player.is_active:
                player_start = PlayerStartState(
                    name=player.name,
                    id=player.id,
                    chips=player.chips,
                    position=player.position_name,
                    position_index=player.position_index,
                    hole_cards=[str(card) for card in player.hole_cards]  # Convert to strings
                )
                players_start_state.append(player_start)
        
        # Start hand logging
        self.hand_history.start_new_hand(
            hand_number=self.hand_number,
            dealer_position=self.dealer_position,
            small_blind=self.small_blind,
            big_blind=self.big_blind,
            players_start_state=players_start_state
        )
    
    def _log_betting_round_start(self):
        """Log the start of a betting round"""
        # Convert GamePhase to HandPhase
        phase_mapping = {
            GamePhase.PRE_FLOP: HandPhase.PRE_FLOP,
            GamePhase.FLOP: HandPhase.FLOP,
            GamePhase.TURN: HandPhase.TURN,
            GamePhase.RIVER: HandPhase.RIVER,
            GamePhase.SHOWDOWN: HandPhase.SHOWDOWN
        }
        
        hand_phase = phase_mapping.get(self.phase, HandPhase.PRE_FLOP)
        active_players = [p.name for p in self.players if p.is_active and not p.is_folded]
        community_cards = [str(card) for card in self.community_cards]
        
        self.hand_history.start_betting_round(
            phase=hand_phase,
            pot_before=self.pot,
            current_bet_before=self.current_bet,
            community_cards=community_cards,
            active_players=active_players
        )
    
    def _log_betting_round_end(self):
        """Log the end of a betting round"""
        if self.hand_history.current_betting_round:
            self.hand_history.end_betting_round()
    
    def _log_blind_actions(self):
        """Log blind actions to hand history manager"""
        for action in self.current_round_actions:
            if action.action in [PlayerActionType.PAY_SB, PlayerActionType.PAY_BB]:
                self.hand_history.add_player_action(
                    player_name=action.player_name,
                    player_id=action.player_id,
                    action=action.action.value if hasattr(action.action, 'value') else str(action.action),
                    amount=action.amount,
                    chips_before=action.chips_before,
                    chips_after=action.chips_after,
                    current_bet_after=action.current_bet_after,
                    pot_after=self.pot,
                    current_bet_table=self.current_bet
                )
    
    def _log_showdown(self, winners: List[Player]):
        """Log showdown information"""
        active_players = [p for p in self.players if not p.is_folded and p.is_active]
        
        if len(active_players) <= 1:
            # No actual showdown, just one player left
            return
        
        # Create player hands dictionary with actual hand strengths
        player_hands = {}
        for player in active_players:
            # Calculate hand strength using HandEvaluator
            hand_rank, tiebreakers = HandEvaluator.evaluate_hand(player.hole_cards, self.community_cards)
            hand_strength = HandEvaluator.get_detailed_hand_name(hand_rank, tiebreakers)
            
            player_hands[player.name] = {
                'hole_cards': [str(card) for card in player.hole_cards],
                'hand_strength': hand_strength
            }
        
        # Create pot distribution
        pot_distribution = {}
        pot_share = self.pot // len(winners)
        remainder = self.pot % len(winners)
        
        for i, winner in enumerate(winners):
            share = pot_share + (1 if i < remainder else 0)
            pot_distribution[winner.name] = share
        
        self.hand_history.add_showdown(
            pot=self.pot,
            community_cards=[str(card) for card in self.community_cards],
            player_hands=player_hands,
            winners=[winner.name for winner in winners],
            pot_distribution=pot_distribution
        )
    
    def _log_hand_end(self):
        """Log the end of the hand"""
        final_chip_counts = {player.name: player.chips for player in self.players}
        self.hand_history.end_hand(
            final_pot=self.pot,
            final_chip_counts=final_chip_counts
        )
    
    def get_hand_history_manager(self) -> HandHistoryManager:
        """Get the hand history manager"""
        return self.hand_history
    
    def display_hand_summary(self, hand_number: int = None):
        """Display a summary of the most recent or specified hand"""
        if hand_number is None:
            hand_number = self.hand_number
        
        narrative = self.hand_history.reconstruct_hand_narrative(hand_number)
        print(narrative)
    
    def get_player_statistics(self, player_name: str) -> Dict[str, Any]:
        """Get comprehensive statistics for a player"""
        return self.hand_history.get_player_statistics(player_name)
    
    def export_hand_history(self, filename: str):
        """Export all hand history to a JSON file"""
        self.hand_history.export_to_json(filename)
        print(f"Hand history exported to {filename}")
