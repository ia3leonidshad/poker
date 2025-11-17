import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum

from players.base_player import Player


class HandPhase(Enum):
    PRE_FLOP = "pre_flop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"
    SHOWDOWN = "showdown"

@dataclass
class PlayerAction:
    """Represents a single player action"""
    player_name: str
    player_id: int
    action: str  # fold, check, call, raise, all_in
    amount: int
    chips_before: int
    chips_after: int
    current_bet_after: int
    timestamp: str

@dataclass
class PlayerStartState:
    """Player state at the start of a hand"""
    name: str
    id: int
    chips: int
    position: str
    position_index: int
    hole_cards: List[str]  # Will be empty for other players in reconstructed history

@dataclass
class BettingRound:
    """Complete betting round information"""
    phase: HandPhase
    pot_before: int
    pot_after: int
    current_bet_before: int
    current_bet_after: int
    community_cards: List[str]
    actions: List[PlayerAction]
    active_players_before: List[str]
    active_players_after: List[str]

@dataclass
class ShowdownInfo:
    """Showdown information"""
    pot: int
    community_cards: List[str]
    player_hands: Dict[str, Dict[str, Any]]  # player_name -> {hole_cards, hand_strength}
    winners: List[str]
    pot_distribution: Dict[str, int]  # player_name -> amount_won

@dataclass
class HandHistory:
    """Complete history of a single hand"""
    hand_number: int
    timestamp: str
    dealer_position: int
    small_blind: int
    big_blind: int
    starting_pot: int
    
    # Player information
    players_start_state: List[PlayerStartState]
    
    # Betting rounds
    betting_rounds: List[BettingRound]
    
    # Showdown (if reached)
    showdown: Optional[ShowdownInfo]
    
    # Final results
    final_pot: int
    final_chip_counts: Dict[str, int]  # player_name -> final_chips
    net_changes: Dict[str, int]  # player_name -> net_change

class HandHistoryManager:
    """Manages the complete history of all hands played"""
    
    def __init__(self):
        self.hands: List[HandHistory] = []
        self.current_hand: Optional[HandHistory] = None
        self.current_betting_round: Optional[BettingRound] = None
        
    def start_new_hand(self, hand_number: int, dealer_position: int, 
                      small_blind: int, big_blind: int, players_start_state: List[PlayerStartState]):
        """Start tracking a new hand"""
        self.current_hand = HandHistory(
            hand_number=hand_number,
            timestamp=datetime.now().isoformat(),
            dealer_position=dealer_position,
            small_blind=small_blind,
            big_blind=big_blind,
            starting_pot=0,
            players_start_state=players_start_state,
            betting_rounds=[],
            showdown=None,
            final_pot=0,
            final_chip_counts={},
            net_changes={}
        )
    
    def start_betting_round(self, phase: HandPhase, pot_before: int, current_bet_before: int,
                           community_cards: List[str], active_players: List[str]):
        """Start a new betting round"""
        if not self.current_hand:
            raise ValueError("No active hand to add betting round to")
            
        self.current_betting_round = BettingRound(
            phase=phase,
            pot_before=pot_before,
            pot_after=pot_before,  # Will be updated as actions occur
            current_bet_before=current_bet_before,
            current_bet_after=current_bet_before,  # Will be updated
            community_cards=community_cards.copy(),
            actions=[],
            active_players_before=active_players.copy(),
            active_players_after=active_players.copy()  # Will be updated
        )
    
    def add_player_action(self, player_name: str, player_id: int, action: str, amount: int,
                         chips_before: int, chips_after: int, current_bet_after: int,
                         pot_after: int, current_bet_table: int):
        """Add a player action to the current betting round"""
        if not self.current_betting_round:
            raise ValueError("No active betting round to add action to")
            
        player_action = PlayerAction(
            player_name=player_name,
            player_id=player_id,
            action=action,
            amount=amount,
            chips_before=chips_before,
            chips_after=chips_after,
            current_bet_after=current_bet_after,
            timestamp=datetime.now().isoformat()
        )
        
        self.current_betting_round.actions.append(player_action)
        self.current_betting_round.pot_after = pot_after
        self.current_betting_round.current_bet_after = current_bet_table
        
        # Update active players if player folded
        if action == "fold" and player_name in self.current_betting_round.active_players_after:
            self.current_betting_round.active_players_after.remove(player_name)
    
    def end_betting_round(self):
        """End the current betting round and add it to the hand"""
        if not self.current_hand or not self.current_betting_round:
            raise ValueError("No active hand or betting round to end")
            
        self.current_hand.betting_rounds.append(self.current_betting_round)
        self.current_betting_round = None
    
    def add_showdown(self, pot: int, community_cards: List[str], 
                    player_hands: Dict[str, Dict[str, Any]], winners: List[str],
                    pot_distribution: Dict[str, int]):
        """Add showdown information"""
        if not self.current_hand:
            raise ValueError("No active hand to add showdown to")
            
        self.current_hand.showdown = ShowdownInfo(
            pot=pot,
            community_cards=community_cards.copy(),
            player_hands=player_hands.copy(),
            winners=winners.copy(),
            pot_distribution=pot_distribution.copy()
        )
    
    def end_hand(self, final_pot: int, final_chip_counts: Dict[str, int]):
        """End the current hand and calculate final results"""
        if not self.current_hand:
            raise ValueError("No active hand to end")
            
        self.current_hand.final_pot = final_pot
        self.current_hand.final_chip_counts = final_chip_counts.copy()
        
        # Calculate net changes
        for player_state in self.current_hand.players_start_state:
            starting_chips = player_state.chips
            final_chips = final_chip_counts.get(player_state.name, starting_chips)
            self.current_hand.net_changes[player_state.name] = final_chips - starting_chips
        
        # Add completed hand to history
        self.hands.append(self.current_hand)
        self.current_hand = None
    
    def get_hand_history(self, hand_number: int) -> Optional[HandHistory]:
        """Get the history of a specific hand"""
        for hand in self.hands:
            if hand.hand_number == hand_number:
                return hand
        return None
    
    def get_all_hands(self) -> List[HandHistory]:
        """Get all hand histories"""
        return self.hands.copy()
    
    def export_to_json(self, filename: str):
        """Export all hand histories to a JSON file"""
        data = {
            "hands": [asdict(hand) for hand in self.hands],
            "export_timestamp": datetime.now().isoformat(),
            "total_hands": len(self.hands)
        }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
    
    def import_from_json(self, filename: str):
        """Import hand histories from a JSON file"""
        with open(filename, 'r') as f:
            data = json.load(f)
        
        self.hands = []
        for hand_data in data.get("hands", []):
            # Convert phase strings back to enums
            for betting_round in hand_data.get("betting_rounds", []):
                betting_round["phase"] = HandPhase(betting_round["phase"])
            
            # Reconstruct dataclass objects
            hand = HandHistory(**hand_data)
            self.hands.append(hand)
    
    def get_player_statistics(self, player_name: str) -> Dict[str, Any]:
        """Get comprehensive statistics for a specific player"""
        player_hands = [hand for hand in self.hands 
                       if any(p.name == player_name for p in hand.players_start_state)]
        
        if not player_hands:
            return {}
        
        total_hands = len(player_hands)
        total_net = sum(hand.net_changes.get(player_name, 0) for hand in player_hands)
        
        # Count wins (hands where net change is positive)
        wins = sum(1 for hand in player_hands if hand.net_changes.get(player_name, 0) > 0)
        
        # Count showdowns reached
        showdowns = sum(1 for hand in player_hands 
                       if hand.showdown and player_name in hand.showdown.player_hands)
        
        # Count different actions
        action_counts = {}
        for hand in player_hands:
            for betting_round in hand.betting_rounds:
                for action in betting_round.actions:
                    if action.player_name == player_name:
                        action_counts[action.action] = action_counts.get(action.action, 0) + 1
        
        return {
            "player_name": player_name,
            "total_hands": total_hands,
            "total_net_change": total_net,
            "average_net_per_hand": total_net / total_hands if total_hands > 0 else 0,
            "wins": wins,
            "win_rate": wins / total_hands if total_hands > 0 else 0,
            "showdowns_reached": showdowns,
            "showdown_rate": showdowns / total_hands if total_hands > 0 else 0,
            "action_counts": action_counts
        }
    
    def reconstruct_hand_narrative(self, hand_number: int) -> str:
        """Generate a human-readable narrative of a specific hand"""
        hand = self.get_hand_history(hand_number)
        if not hand:
            return f"Hand {hand_number} not found"
        
        narrative = []
        narrative.append(f"=== HAND {hand.hand_number} ===")
        narrative.append(f"Timestamp: {hand.timestamp}")
        narrative.append(f"Blinds: ${hand.small_blind}/${hand.big_blind}")
        narrative.append("")
        
        # Starting positions and chip counts
        narrative.append("STARTING POSITIONS:")
        for player in hand.players_start_state:
            narrative.append(f"  {player.name} ({player.position}): ${player.chips}")
        narrative.append("")
        
        # Betting rounds
        for betting_round in hand.betting_rounds:
            narrative.append(f"--- {betting_round.phase.value.upper()} ---")
            if betting_round.community_cards:
                cards_str = ', '.join(betting_round.community_cards)
                narrative.append(f"Board: [{cards_str}]")
            narrative.append(f"Pot: ${betting_round.pot_before} -> ${betting_round.pot_after}")
            narrative.append("")
            
            if betting_round.actions:
                narrative.append("Actions:")
                for action in betting_round.actions:
                    if action.action == "fold":
                        narrative.append(f"  {action.player_name} folds")
                    elif action.action == "check":
                        narrative.append(f"  {action.player_name} checks")
                    elif action.action == "call":
                        narrative.append(f"  {action.player_name} calls ${action.amount}")
                    elif action.action == "raise":
                        narrative.append(f"  {action.player_name} raises to ${action.current_bet_after} (${action.amount})")
                    elif action.action == "all_in":
                        narrative.append(f"  {action.player_name} all_ins ${action.amount}")
                    elif action.action == "pay_sb":
                        narrative.append(f"  {action.player_name} posts small blind ${action.amount}")
                    elif action.action == "pay_bb":
                        narrative.append(f"  {action.player_name} posts big blind ${action.amount}")
                    else:
                        # Fallback for any other action types
                        if action.amount > 0:
                            narrative.append(f"  {action.player_name} {action.action}s ${action.amount}")
                        else:
                            narrative.append(f"  {action.player_name} {action.action}s")
            narrative.append("")
        
        # Showdown
        if hand.showdown:
            narrative.append("--- SHOWDOWN ---")
            board_str = ', '.join(hand.showdown.community_cards)
            narrative.append(f"Final Board: [{board_str}]")
            narrative.append(f"Final Pot: ${hand.showdown.pot}")
            narrative.append("")
            
            narrative.append("Player Hands:")
            for player_name, hand_info in hand.showdown.player_hands.items():
                cards_str = ', '.join(hand_info.get('hole_cards', []))
                strength = hand_info.get('hand_strength', 'Unknown')
                narrative.append(f"  {player_name}: [{cards_str}] - {strength}")
            narrative.append("")
            
            winners_str = ', '.join(hand.showdown.winners)
            narrative.append(f"Winner(s): {winners_str}")
            
            if len(hand.showdown.winners) > 1:
                narrative.append("Pot Distribution:")
                for player, amount in hand.showdown.pot_distribution.items():
                    narrative.append(f"  {player}: ${amount}")
        
        # Final results
        narrative.append("")
        narrative.append("FINAL CHIP COUNTS:")
        for player_name, final_chips in hand.final_chip_counts.items():
            net_change = hand.net_changes.get(player_name, 0)
            change_str = f"(+${net_change})" if net_change > 0 else f"(-${abs(net_change)})" if net_change < 0 else "(±$0)"
            narrative.append(f"  {player_name}: ${final_chips} {change_str}")
        
        return '\n'.join(narrative)
