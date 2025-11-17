from typing import Tuple
from players.base_player import Player, PlayerActionType
from core.game_context import GameContext

class DummyPlayer(Player):
    """
    Simple dummy player that always checks or calls.
    This player demonstrates the new GameContext interface and serves
    as a baseline for testing more complex strategies.
    """
    
    def decide_action(self, game_context: GameContext) -> Tuple[str, int]:
        """
        Simple strategy: always check if possible, otherwise call if affordable, fold if not.
        
        Args:
            game_context: Complete observable game state
            
        Returns:
            Tuple of (action, amount)
        """
        # If already folded or all-in, check
        if self.is_folded or self.is_all_in:
            return PlayerActionType.CHECK, 0
        
        amount_to_call = game_context.get_amount_to_call()
        
        # If no bet to call, check
        if game_context.can_check():
            return PlayerActionType.CHECK, 0
        
        # If can afford to call, call
        if game_context.can_call():
            return PlayerActionType.CALL, amount_to_call
        
        # If can't afford to call but has some chips, go all-in
        if self.chips > 0:
            return PlayerActionType.ALL_IN, self.chips
        
        # Otherwise fold
        return PlayerActionType.FOLD, 0
