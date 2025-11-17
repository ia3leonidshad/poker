"""
Advanced Hand Analysis and Logging System
Provides detailed post-hand analysis, decision quality assessment, and player statistics
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
from hand_history import HandHistory, HandHistoryManager, PlayerAction, BettingRound
from core.game_context import GamePhase

class LogLevel(Enum):
    """Different levels of logging detail"""
    BASIC = "basic"           # Winner, pot size, key actions
    DETAILED = "detailed"     # Complete action sequence
    STRATEGIC = "strategic"   # Pot odds, position analysis, decision quality
    COMPREHENSIVE = "comprehensive"  # All of the above plus historical context

@dataclass
class DecisionAnalysis:
    """Analysis of a single player decision"""
    player_name: str
    action: str
    amount: int
    pot_odds: float
    position: str
    chips_before: int
    chips_after: int
    was_optimal: Optional[bool] = None
    alternative_actions: List[str] = None
    analysis_notes: str = ""

@dataclass
class HandSummary:
    """Concise summary of a hand"""
    hand_number: int
    winner_names: List[str]
    pot_size: int
    num_players: int
    phases_reached: List[str]
    key_actions: List[str]
    biggest_pot_contribution: Tuple[str, int]  # (player_name, amount)

class HandAnalyzer:
    """Advanced hand analysis and logging system"""
    
    def __init__(self, hand_history_manager: HandHistoryManager):
        self.history_manager = hand_history_manager
        self.log_level = LogLevel.DETAILED
    
    def set_log_level(self, level: LogLevel):
        """Set the logging detail level"""
        self.log_level = level
    
    def analyze_hand(self, hand_number: int) -> Dict[str, Any]:
        """Perform comprehensive analysis of a specific hand"""
        hand = self.history_manager.get_hand_history(hand_number)
        if not hand:
            return {"error": f"Hand {hand_number} not found"}
        
        analysis = {
            "hand_number": hand_number,
            "basic_info": self._get_basic_info(hand),
            "summary": self._create_hand_summary(hand),
        }
        
        if self.log_level.value in ["detailed", "strategic", "comprehensive"]:
            analysis["detailed_actions"] = self._analyze_actions(hand)
            analysis["betting_patterns"] = self._analyze_betting_patterns(hand)
        
        if self.log_level.value in ["strategic", "comprehensive"]:
            analysis["decision_analysis"] = self._analyze_decisions(hand)
            analysis["position_analysis"] = self._analyze_positions(hand)
            analysis["pot_odds_analysis"] = self._analyze_pot_odds(hand)
        
        if self.log_level.value == "comprehensive":
            analysis["player_tendencies"] = self._analyze_player_tendencies(hand)
            analysis["historical_context"] = self._get_historical_context(hand)
        
        return analysis
    
    def _get_basic_info(self, hand: HandHistory) -> Dict[str, Any]:
        """Extract basic hand information"""
        return {
            "timestamp": hand.timestamp,
            "blinds": f"${hand.small_blind}/${hand.big_blind}",
            "starting_pot": hand.starting_pot,
            "final_pot": hand.final_pot,
            "num_players": len(hand.players_start_state),
            "dealer_position": hand.dealer_position,
            "phases_played": [round.phase.value for round in hand.betting_rounds],
            "winner_names": hand.showdown.winners if hand.showdown else ["Unknown"],
            "pot_distribution": hand.showdown.pot_distribution if hand.showdown else {}
        }
    
    def _create_hand_summary(self, hand: HandHistory) -> HandSummary:
        """Create a concise hand summary"""
        phases_reached = [round.phase.value for round in hand.betting_rounds]
        
        # Find key actions (raises, all-ins, big calls)
        key_actions = []
        biggest_contribution = ("", 0)
        
        for betting_round in hand.betting_rounds:
            for action in betting_round.actions:
                if action.action in ["raise", "all_in"]:
                    key_actions.append(f"{action.player_name} {action.action}s ${action.amount}")
                
                # Track biggest pot contribution
                if action.amount > biggest_contribution[1]:
                    biggest_contribution = (action.player_name, action.amount)
        
        winner_names = hand.showdown.winners if hand.showdown else ["Unknown"]
        
        return HandSummary(
            hand_number=hand.hand_number,
            winner_names=winner_names,
            pot_size=hand.final_pot,
            num_players=len(hand.players_start_state),
            phases_reached=phases_reached,
            key_actions=key_actions[:5],  # Limit to top 5 key actions
            biggest_pot_contribution=biggest_contribution
        )
    
    def _analyze_actions(self, hand: HandHistory) -> List[Dict[str, Any]]:
        """Analyze all actions in the hand"""
        action_analysis = []
        
        for betting_round in hand.betting_rounds:
            round_analysis = {
                "phase": betting_round.phase.value,
                "pot_before": betting_round.pot_before,
                "pot_after": betting_round.pot_after,
                "community_cards": betting_round.community_cards,
                "actions": []
            }
            
            for action in betting_round.actions:
                action_info = {
                    "player": action.player_name,
                    "action": action.action,
                    "amount": action.amount,
                    "chips_before": action.chips_before,
                    "chips_after": action.chips_after,
                    "timestamp": action.timestamp
                }
                round_analysis["actions"].append(action_info)
            
            action_analysis.append(round_analysis)
        
        return action_analysis
    
    def _analyze_betting_patterns(self, hand: HandHistory) -> Dict[str, Any]:
        """Analyze betting patterns and aggression"""
        patterns = {
            "total_raises": 0,
            "total_calls": 0,
            "total_folds": 0,
            "total_checks": 0,
            "most_aggressive_player": "",
            "most_passive_player": "",
            "aggression_by_phase": {}
        }
        
        player_aggression = {}
        
        for betting_round in hand.betting_rounds:
            phase_aggression = {"raises": 0, "calls": 0, "folds": 0, "checks": 0}
            
            for action in betting_round.actions:
                player_name = action.player_name
                action_type = action.action
                
                # Count actions
                if action_type == "raise":
                    patterns["total_raises"] += 1
                    phase_aggression["raises"] += 1
                elif action_type == "call":
                    patterns["total_calls"] += 1
                    phase_aggression["calls"] += 1
                elif action_type == "fold":
                    patterns["total_folds"] += 1
                    phase_aggression["folds"] += 1
                elif action_type == "check":
                    patterns["total_checks"] += 1
                    phase_aggression["checks"] += 1
                
                # Track player aggression
                if player_name not in player_aggression:
                    player_aggression[player_name] = {"aggressive": 0, "passive": 0}
                
                if action_type in ["raise", "all_in"]:
                    player_aggression[player_name]["aggressive"] += 1
                elif action_type in ["call", "check"]:
                    player_aggression[player_name]["passive"] += 1
            
            patterns["aggression_by_phase"][betting_round.phase.value] = phase_aggression
        
        # Determine most/least aggressive players
        if player_aggression:
            most_aggressive = max(player_aggression.items(), 
                                key=lambda x: x[1]["aggressive"])
            most_passive = max(player_aggression.items(), 
                             key=lambda x: x[1]["passive"])
            
            patterns["most_aggressive_player"] = most_aggressive[0]
            patterns["most_passive_player"] = most_passive[0]
            patterns["player_aggression_scores"] = player_aggression
        
        return patterns
    
    def _analyze_decisions(self, hand: HandHistory) -> List[DecisionAnalysis]:
        """Analyze the quality of player decisions"""
        decision_analyses = []
        
        for betting_round in hand.betting_rounds:
            pot_before = betting_round.pot_before
            
            for action in betting_round.actions:
                # Calculate pot odds for this decision
                pot_odds = 0.0
                if action.amount > 0 and pot_before > 0:
                    pot_odds = action.amount / (pot_before + action.amount)
                
                # Basic decision analysis
                analysis = DecisionAnalysis(
                    player_name=action.player_name,
                    action=action.action,
                    amount=action.amount,
                    pot_odds=pot_odds,
                    position="Unknown",  # Would need position tracking
                    chips_before=action.chips_before,
                    chips_after=action.chips_after,
                    analysis_notes=self._generate_decision_notes(action, pot_odds)
                )
                
                decision_analyses.append(analysis)
        
        return decision_analyses
    
    def _generate_decision_notes(self, action: PlayerAction, pot_odds: float) -> str:
        """Generate analysis notes for a decision"""
        notes = []
        
        if action.action == "fold":
            notes.append("Folded - avoided further investment")
        elif action.action == "call":
            if pot_odds > 0.3:
                notes.append("Expensive call - high pot odds")
            else:
                notes.append("Reasonable call - good pot odds")
        elif action.action == "raise":
            notes.append("Aggressive play - building pot or bluffing")
        elif action.action == "all_in":
            notes.append("Maximum commitment - high confidence or desperation")
        
        return "; ".join(notes)
    
    def _analyze_positions(self, hand: HandHistory) -> Dict[str, Any]:
        """Analyze positional play"""
        position_analysis = {
            "early_position_actions": [],
            "middle_position_actions": [],
            "late_position_actions": [],
            "position_advantage_utilized": False
        }
        
        # This would require more detailed position tracking
        # For now, return basic structure
        return position_analysis
    
    def _analyze_pot_odds(self, hand: HandHistory) -> Dict[str, Any]:
        """Analyze pot odds throughout the hand"""
        pot_odds_analysis = {
            "critical_decisions": [],
            "good_pot_odds_calls": [],
            "bad_pot_odds_calls": [],
            "average_pot_odds": 0.0
        }
        
        all_pot_odds = []
        
        for betting_round in hand.betting_rounds:
            pot_before = betting_round.pot_before
            
            for action in betting_round.actions:
                if action.action == "call" and action.amount > 0:
                    pot_odds = action.amount / (pot_before + action.amount)
                    all_pot_odds.append(pot_odds)
                    
                    decision_info = {
                        "player": action.player_name,
                        "phase": betting_round.phase.value,
                        "pot_odds": pot_odds,
                        "amount": action.amount,
                        "pot_size": pot_before
                    }
                    
                    if pot_odds < 0.25:  # Good pot odds
                        pot_odds_analysis["good_pot_odds_calls"].append(decision_info)
                    elif pot_odds > 0.4:  # Poor pot odds
                        pot_odds_analysis["bad_pot_odds_calls"].append(decision_info)
        
        if all_pot_odds:
            pot_odds_analysis["average_pot_odds"] = sum(all_pot_odds) / len(all_pot_odds)
        
        return pot_odds_analysis
    
    def _analyze_player_tendencies(self, hand: HandHistory) -> Dict[str, Any]:
        """Analyze player tendencies in this hand"""
        tendencies = {}
        
        for player_start in hand.players_start_state:
            player_name = player_start.name
            player_actions = []
            
            # Collect all actions for this player
            for betting_round in hand.betting_rounds:
                for action in betting_round.actions:
                    if action.player_name == player_name:
                        player_actions.append(action.action)
            
            # Analyze tendencies
            total_actions = len(player_actions)
            if total_actions > 0:
                aggressive_actions = sum(1 for a in player_actions if a in ["raise", "all_in"])
                passive_actions = sum(1 for a in player_actions if a in ["call", "check"])
                
                tendencies[player_name] = {
                    "total_actions": total_actions,
                    "aggression_ratio": aggressive_actions / total_actions,
                    "passivity_ratio": passive_actions / total_actions,
                    "actions": player_actions,
                    "tendency": "aggressive" if aggressive_actions > passive_actions else "passive"
                }
        
        return tendencies
    
    def _get_historical_context(self, hand: HandHistory) -> Dict[str, Any]:
        """Get historical context for players in this hand"""
        context = {
            "player_histories": {},
            "session_trends": {}
        }
        
        # Get statistics for each player
        for player_start in hand.players_start_state:
            player_stats = self.history_manager.get_player_statistics(player_start.name)
            context["player_histories"][player_start.name] = player_stats
        
        return context
    
    def display_hand_analysis(self, hand_number: int, level: LogLevel = None):
        """Display formatted hand analysis"""
        if level:
            original_level = self.log_level
            self.set_log_level(level)
        
        analysis = self.analyze_hand(hand_number)
        
        if "error" in analysis:
            print(analysis["error"])
            return
        
        print(f"\n{'='*60}")
        print(f"HAND {hand_number} ANALYSIS ({self.log_level.value.upper()})")
        print(f"{'='*60}")
        
        # Basic info
        basic = analysis["basic_info"]
        print(f"Timestamp: {basic['timestamp']}")
        print(f"Blinds: {basic['blinds']}")
        print(f"Players: {basic['num_players']}")
        print(f"Final Pot: ${basic['final_pot']}")
        print(f"Winner(s): {', '.join(basic['winner_names'])}")
        print(f"Phases: {' → '.join(basic['phases_played'])}")
        
        # Summary
        summary = analysis["summary"]
        print(f"\nKEY ACTIONS:")
        for action in summary.key_actions:
            print(f"  • {action}")
        
        if summary.biggest_pot_contribution[0]:
            print(f"Biggest contribution: {summary.biggest_pot_contribution[0]} (${summary.biggest_pot_contribution[1]})")
        
        # Detailed analysis based on log level
        if self.log_level.value in ["detailed", "strategic", "comprehensive"]:
            self._display_betting_patterns(analysis.get("betting_patterns", {}))
        
        if self.log_level.value in ["strategic", "comprehensive"]:
            self._display_decision_analysis(analysis.get("decision_analysis", []))
            self._display_pot_odds_analysis(analysis.get("pot_odds_analysis", {}))
        
        if self.log_level.value == "comprehensive":
            self._display_player_tendencies(analysis.get("player_tendencies", {}))
        
        # Restore original log level
        if level:
            self.set_log_level(original_level)
    
    def _display_betting_patterns(self, patterns: Dict[str, Any]):
        """Display betting pattern analysis"""
        print(f"\nBETTING PATTERNS:")
        print(f"  Raises: {patterns.get('total_raises', 0)}")
        print(f"  Calls: {patterns.get('total_calls', 0)}")
        print(f"  Folds: {patterns.get('total_folds', 0)}")
        print(f"  Checks: {patterns.get('total_checks', 0)}")
        
        if patterns.get('most_aggressive_player'):
            print(f"  Most aggressive: {patterns['most_aggressive_player']}")
        if patterns.get('most_passive_player'):
            print(f"  Most passive: {patterns['most_passive_player']}")
    
    def _display_decision_analysis(self, decisions: List[DecisionAnalysis]):
        """Display decision quality analysis"""
        print(f"\nDECISION ANALYSIS:")
        
        critical_decisions = [d for d in decisions if d.action in ["raise", "all_in", "fold"]]
        
        for decision in critical_decisions[:5]:  # Show top 5 critical decisions
            print(f"  {decision.player_name}: {decision.action}")
            if decision.amount > 0:
                print(f"    Amount: ${decision.amount}, Pot odds: {decision.pot_odds:.2%}")
            print(f"    Notes: {decision.analysis_notes}")
    
    def _display_pot_odds_analysis(self, pot_odds: Dict[str, Any]):
        """Display pot odds analysis"""
        print(f"\nPOT ODDS ANALYSIS:")
        print(f"  Average pot odds: {pot_odds.get('average_pot_odds', 0):.2%}")
        
        good_calls = pot_odds.get('good_pot_odds_calls', [])
        bad_calls = pot_odds.get('bad_pot_odds_calls', [])
        
        if good_calls:
            print(f"  Good pot odds calls: {len(good_calls)}")
        if bad_calls:
            print(f"  Poor pot odds calls: {len(bad_calls)}")
            for call in bad_calls[:3]:  # Show worst 3
                print(f"    {call['player']}: {call['pot_odds']:.2%} pot odds (${call['amount']} into ${call['pot_size']})")
    
    def _display_player_tendencies(self, tendencies: Dict[str, Any]):
        """Display player tendency analysis"""
        print(f"\nPLAYER TENDENCIES:")
        
        for player, data in tendencies.items():
            print(f"  {player}: {data['tendency']} ({data['aggression_ratio']:.1%} aggressive)")
    
    def export_analysis(self, hand_number: int, filename: str):
        """Export detailed hand analysis to JSON"""
        analysis = self.analyze_hand(hand_number)
        
        with open(filename, 'w') as f:
            json.dump(analysis, f, indent=2, default=str)
        
        print(f"Hand {hand_number} analysis exported to {filename}")
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Get summary of the entire session"""
        all_hands = self.history_manager.get_all_hands()
        
        if not all_hands:
            return {"error": "No hands played"}
        
        summary = {
            "total_hands": len(all_hands),
            "total_pot_value": sum(hand.final_pot for hand in all_hands),
            "average_pot_size": sum(hand.final_pot for hand in all_hands) / len(all_hands),
            "players": set(),
            "biggest_pot": 0,
            "biggest_pot_hand": 0,
            "most_active_player": "",
            "session_winner": ""
        }
        
        player_totals = {}
        
        for hand in all_hands:
            # Track biggest pot
            if hand.final_pot > summary["biggest_pot"]:
                summary["biggest_pot"] = hand.final_pot
                summary["biggest_pot_hand"] = hand.hand_number
            
            # Track players and their results
            for player_name, net_change in hand.net_changes.items():
                summary["players"].add(player_name)
                if player_name not in player_totals:
                    player_totals[player_name] = 0
                player_totals[player_name] += net_change
        
        # Find session winner
        if player_totals:
            session_winner = max(player_totals.items(), key=lambda x: x[1])
            summary["session_winner"] = f"{session_winner[0]} (+${session_winner[1]})"
            summary["player_results"] = player_totals
        
        summary["players"] = list(summary["players"])
        
        return summary
    
    def display_session_summary(self):
        """Display formatted session summary"""
        summary = self.get_session_summary()
        
        if "error" in summary:
            print(summary["error"])
            return
        
        print(f"\n{'='*60}")
        print(f"SESSION SUMMARY")
        print(f"{'='*60}")
        print(f"Total hands played: {summary['total_hands']}")
        print(f"Total pot value: ${summary['total_pot_value']}")
        print(f"Average pot size: ${summary['average_pot_size']:.2f}")
        print(f"Biggest pot: ${summary['biggest_pot']} (Hand {summary['biggest_pot_hand']})")
        print(f"Players: {', '.join(summary['players'])}")
        print(f"Session winner: {summary['session_winner']}")
        
        print(f"\nFINAL RESULTS:")
        for player, result in summary.get('player_results', {}).items():
            change_str = f"+${result}" if result >= 0 else f"-${abs(result)}"
            print(f"  {player}: {change_str}")
