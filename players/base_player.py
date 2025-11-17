from abc import ABC, abstractmethod
from typing import List, Tuple
from card import Card
from core.game_context import GameContext

class PlayerActionType:
    """Constants for player actions"""
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    RAISE = "raise"
    ALL_IN = "all_in"
    PAY_SB = "pay_sb"
    PAY_BB = "pay_bb"

class Player(ABC):
    """
    Simplified base player class that receives comprehensive game context
    for decision making. Designed to support future complex strategies.
    """
    
    def __init__(self, name: str, chips: int):
        self.name = name
        self.id = None
        self.chips = chips
        self.hole_cards: List[Card] = []
        self.current_bet = 0
        self.total_bet_this_hand = 0
        self.is_folded = False
        self.is_all_in = False
        self.is_active = True
        self.position_index: int = 0
        self.position_name: str = ""
        self.starting_chips_this_hand = chips
    
    @abstractmethod
    def decide_action(self, game_context: GameContext) -> Tuple[str, int]:
        """
        Make a decision based on complete observable game context.
        
        Args:
            game_context: Complete observable state including:
                - Current game state (pot, bets, community cards)
                - Player's own state (chips, hole cards, position)
                - All observable player states
                - Current betting round actions
                - Hand history (for advanced strategies)
        
        Returns:
            Tuple of (action, amount) where:
            - action: One of PlayerActionType constants
            - amount: Bet amount for raises, or amount to call for calls
        """
        pass
    
    def receive_cards(self, cards: List[Card]):
        """Receive hole cards"""
        self.hole_cards = cards
    
    def reset_for_new_hand(self):
        """Reset player state for a new hand"""
        self.hole_cards = []
        self.current_bet = 0
        self.total_bet_this_hand = 0
        self.is_folded = False
        self.is_all_in = False
        self.is_active = self.chips > 0
        self.starting_chips_this_hand = self.chips
    
    def reset_for_new_round(self):
        """Reset player state for a new betting round"""
        self.current_bet = 0
    
    def can_bet(self, amount: int) -> bool:
        """Check if player can make a bet of given amount"""
        return self.chips >= amount and not self.is_folded and not self.is_all_in
    
    def place_bet(self, amount: int) -> int:
        """Place a bet and return the actual amount bet"""
        if self.is_folded or self.is_all_in:
            return 0
        
        actual_bet = min(amount, self.chips)
        self.chips -= actual_bet
        self.current_bet += actual_bet
        self.total_bet_this_hand += actual_bet
        
        if self.chips == 0:
            self.is_all_in = True
        
        return actual_bet
    
    def fold(self):
        """Fold the hand"""
        self.is_folded = True
    
    def add_chips(self, amount: int):
        """Add chips to player's stack"""
        self.chips += amount
    
    def __str__(self) -> str:
        status = []
        if self.is_folded:
            status.append("FOLDED")
        if self.is_all_in:
            status.append("ALL-IN")
        if not self.is_active:
            status.append("INACTIVE")
        
        status_str = f" ({', '.join(status)})" if status else ""
        cards_str = f" [{', '.join(str(card) for card in self.hole_cards)}]" if self.hole_cards else ""
        
        return f"{self.name}: ${self.chips}{cards_str}{status_str}"
    
    def __repr__(self) -> str:
        return self.__str__()
