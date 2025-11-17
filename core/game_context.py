from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from card import Card
from enum import Enum

class GamePhase(Enum):
    PRE_FLOP = "pre_flop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"
    SHOWDOWN = "showdown"

@dataclass
class PlayerPosition:
    """Player's position information relative to other active players"""
    active_players_before: int
    active_players_after: int
    total_active_players: int
    position_in_betting_order: int
    position_name: str  # BTN, SB, BB, UTG, etc.

@dataclass
class PlayerState:
    """Observable state of a player at the table"""
    name: str
    id: int
    chips: int
    current_bet: int
    total_bet_this_hand: int
    is_folded: bool
    is_all_in: bool
    is_active: bool
    position_name: str

@dataclass
class PlayerAction:
    """Represents a player action in the current betting round"""
    player_name: str
    player_id: int
    action: str  # fold, check, call, raise, all_in, pay_sb, pay_bb
    amount: int
    chips_before: int
    chips_after: int
    current_bet_after: int
    player_position: str  # BTN, SB, BB, UTG, etc.

@dataclass
class GameContext:
    """
    Comprehensive observable context for player decision making.
    Contains everything a player can legally observe about the game state.
    """
    # Current hand information
    hand_number: int
    phase: GamePhase
    pot: int
    current_bet: int
    min_raise: int
    
    # Player's own state
    player_name: str
    player_chips: int
    player_hole_cards: List[Card]
    player_current_bet: int
    player_position: PlayerPosition
    
    # Observable table state
    community_cards: List[Card]
    all_players: List[PlayerState]  # All players at table
    active_players: List[PlayerState]  # Players still in hand
    dealer_position: int
    
    # Current betting round
    actions_this_round: List[PlayerAction]
    
    # Game settings
    small_blind: int
    big_blind: int
    
    # Hand history access (for advanced strategies)
    hand_history_manager: Optional[Any] = None  # Will be HandHistoryManager
    
    def get_amount_to_call(self) -> int:
        """Calculate amount needed to call current bet"""
        return max(0, self.current_bet - self.player_current_bet)
    
    def get_pot_odds(self) -> float:
        """Calculate pot odds for calling current bet"""
        amount_to_call = self.get_amount_to_call()
        if amount_to_call == 0:
            return 0.0
        total_pot_after_call = self.pot + amount_to_call
        return amount_to_call / total_pot_after_call if total_pot_after_call > 0 else 1.0
    
    def can_check(self) -> bool:
        """Check if player can check (no bet to call)"""
        return self.get_amount_to_call() == 0
    
    def can_call(self) -> bool:
        """Check if player can call current bet"""
        amount_to_call = self.get_amount_to_call()
        return amount_to_call > 0 and self.player_chips >= amount_to_call
    
    def can_raise(self, amount: int) -> bool:
        """Check if player can raise by given amount"""
        total_bet_needed = self.current_bet + amount
        return (amount >= self.min_raise and 
                self.player_chips >= total_bet_needed - self.player_current_bet)
    
    def get_active_players_after_me(self) -> List[PlayerState]:
        """Get list of active players who act after current player"""
        return [p for p in self.active_players 
                if not p.is_folded and not p.is_all_in][-self.player_position.active_players_after:]
    
    def get_aggressive_actions_this_round(self) -> List[PlayerAction]:
        """Get all raise/all-in actions in current betting round"""
        return [action for action in self.actions_this_round 
                if action.action in ['raise', 'all_in']]
    
    def get_blind_actions_this_round(self) -> List[PlayerAction]:
        """Get all blind payment actions in current betting round"""
        return [action for action in self.actions_this_round 
                if action.action in ['pay_sb', 'pay_bb']]
    
    def get_effective_stack(self) -> int:
        """Get effective stack (smallest stack among active players)"""
        if not self.active_players:
            return 0
        return min(player.chips for player in self.active_players)
    
    def get_stack_to_pot_ratio(self) -> float:
        """Calculate Stack-to-Pot Ratio (SPR) for current player"""
        if self.pot == 0:
            return float('inf')
        return self.player_chips / self.pot
    
    def get_min_bet_amount(self) -> int:
        """Get minimum bet amount (usually big blind)"""
        return self.big_blind
