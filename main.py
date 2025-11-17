#!/usr/bin/env python3
"""
Simplified Texas Hold'em Poker Simulator
Clean architecture with comprehensive GameContext for future strategy development
"""
from core.game_context import PlayerState, GameContext
from core.game_engine import GameEngine
from hand_history import HandHistoryManager
from players.base_player import PlayerActionType
from players.dummy_player import DummyPlayer
from hand_analyzer import HandAnalyzer, LogLevel

def format_player_name(player_name: str, player_id: int, current_player_id: int, format_style: str = "suffix") -> str:
    """
    Format player name with 'You' indicator if it's the current player.
    
    Args:
        player_name: The player's name
        player_id: The player's ID  
        current_player_id: The current player's ID
        format_style: "suffix" for " (You)" or "prefix" for "(You) "
    
    Returns:
        Formatted name string with (You) indicator if applicable
    """
    if player_id == current_player_id:
        if format_style == "prefix":
            return f"(You) {player_name}"
        else:  # suffix (default)
            return f"{player_name} (You)"
    return player_name

def main():
    """Run a simplified poker simulation"""
    print("=" * 60)
    print("SIMPLIFIED POKER SIMULATION")
    print("=" * 60)
    
    # Create game engine
    engine = GameEngine(small_blind=5, big_blind=10, seed=42)
    
    # Add dummy players
    players = [
        DummyPlayer("Alice", 1000),
        DummyPlayer("Bob", 1000),
        DummyPlayer("Charlie", 1000)
    ]
    
    for player in players:
        engine.add_player(player)
    
    print(f"Starting game with {len(players)} players")
    print(f"Blinds: ${engine.small_blind}/${engine.big_blind}")
    print()
    
    # Play a few hands
    num_hands = 3
    for hand_num in range(1, num_hands + 1):
        print(f"{'='*20} HAND {hand_num} {'='*20}")
        
        # Show starting chip counts
        print("Starting chips:")
        for player in engine.players:
            print(f"  {player.name}: ${player.chips}")
        print()
        
        # Play the hand
        engine.play_hand()

        # Show results
        print("Hand results:")
        for player in engine.players:
            net_change = player.chips - player.starting_chips_this_hand
            change_str = f"+${net_change}" if net_change >= 0 else f"-${abs(net_change)}"
            print(f"  {player.name}: ${player.chips} ({change_str})")
        print()
        
        # Check if any players are out
        active_players = [p for p in engine.players if p.chips > 0]
        if len(active_players) < 2:
            print("Game over - not enough players with chips!")
            break
    
    # Final results
    print("=" * 60)
    print("FINAL RESULTS")
    print("=" * 60)
    
    sorted_players = sorted(engine.players, key=lambda p: p.chips, reverse=True)
    for i, player in enumerate(sorted_players, 1):
        net_change = player.chips - 1000  # Starting chips
        change_str = f"+${net_change}" if net_change >= 0 else f"-${abs(net_change)}"
        print(f"{i}. {player.name}: ${player.chips} ({change_str})")

    history_manager = engine.get_hand_history_manager()
    for hand in history_manager.hands:
        print(hand)

    for hand_num in range(1, num_hands + 1):
        print(history_manager.reconstruct_hand_narrative(hand_num))


def demonstrate_game_context():
    import random
    """Demonstrate the rich GameContext available to players"""
    print("\n" + "=" * 60)
    print("GAME CONTEXT DEMONSTRATION")
    print("=" * 60)
    
    # Create a custom player that prints the game context
    class ContextDemoPlayer(DummyPlayer):
        def decide_action(self, game_context: GameContext):
            print(f"\n--- {self.name}'s Decision Context ---")
            print(f"Hand: {game_context.hand_number}, Phase: {game_context.phase.value}")
            print(f"Blinds ${game_context.small_blind}/${game_context.big_blind}")
            print(f"Pot: ${game_context.pot}, Current bet: ${game_context.current_bet}")
            print(f"My chips: ${game_context.player_chips}, My cards: {[str(c) for c in game_context.player_hole_cards]}")
            print(f"Community cards: {[str(c) for c in game_context.community_cards]}\n")

            history_manager: HandHistoryManager = game_context.hand_history_manager

            # === STARTING STATE OF ALL PLAYERS ===
            print("=== STARTING STATE OF ALL PLAYERS IN THIS HAND ===")
            if history_manager.current_hand and history_manager.current_hand.players_start_state:
                for player_start in history_manager.current_hand.players_start_state:
                    formatted_name = format_player_name(player_start.name, player_start.id, self.id, "prefix")
                    print(f"Player {formatted_name}: Starting chips=${player_start.chips}, Position={player_start.position}")
            print("End of starting states\n")

            # === FULL BETTING HISTORY ===
            print("=== FULL BETTING HISTORY ===")
            if history_manager.current_hand:
                for betting_round in history_manager.current_hand.betting_rounds:
                    print(f"--- {betting_round.phase.value.upper()} BETTING ROUND ---")
                    
                    # Show community cards for this round
                    if betting_round.community_cards:
                        cards_str = ', '.join(betting_round.community_cards)
                        print(f"Community cards: [{cards_str}]")
                    else:
                        print("Community cards: []")
                    
                    print(f"Pot at start: ${betting_round.pot_before}")
                    
                    # High-level stats for each player at start of betting round
                    print("Player stats at start of this betting round:")
                    # Get players in betting order - we'll use the current game context for this
                    for player_state in game_context.all_players:
                        if player_state.is_active:
                            # Find this player's total bet at the start of this round
                            total_bet_before_round = 0
                            for prev_round in history_manager.current_hand.betting_rounds:
                                if prev_round == betting_round:
                                    break
                                for action in prev_round.actions:
                                    if action.player_name == player_state.name and action.action in ['raise', 'call', 'pay_sb', 'pay_bb']:
                                        total_bet_before_round += action.amount
                            
                            # Calculate chips at start of this betting round
                            # For preflop, we need to account for blinds that were posted before the round "officially" started
                            chips_at_start_of_round = player_state.chips
                            if betting_round.phase.value == 'pre_flop':
                                # Add back any bets made in this round to get starting chips
                                for action in betting_round.actions:
                                    if action.player_name == player_state.name and action.action in ['raise', 'call', 'pay_sb', 'pay_bb']:
                                        chips_at_start_of_round += action.amount
                            
                            formatted_name = format_player_name(player_state.name, player_state.id, self.id)
                            print(f"  {formatted_name}: Chips=${chips_at_start_of_round}, Total bet this hand=${total_bet_before_round}")
                    
                    print("\nActions in this round:")
                    for action in betting_round.actions:
                        formatted_name = format_player_name(action.player_name, action.player_id, self.id)
                        if action.action == 'fold':
                            print(f"  {formatted_name} folds")
                        elif action.action == 'check':
                            print(f"  {formatted_name} checks")
                        elif action.action == 'call':
                            print(f"  {formatted_name} calls ${action.amount}")
                        elif action.action == 'raise':
                            print(f"  {formatted_name} raises to ${action.current_bet_after} (${action.amount})")
                        elif action.action == 'all_in':
                            print(f"  {formatted_name} goes all-in for ${action.amount}")
                        elif action.action == 'pay_sb':
                            print(f"  {formatted_name} posts small blind ${action.amount}")
                        elif action.action == 'pay_bb':
                            print(f"  {formatted_name} posts big blind ${action.amount}")
                        else:
                            print(f"  {formatted_name}: {action.action} ${action.amount}")
                    
                    # Total bet this street for each player at end of round
                    print("\nTotal bet this betting round for each player:")
                    round_bets = {}
                    for action in betting_round.actions:
                        if action.action in ['raise', 'call', 'pay_sb', 'pay_bb']:
                            round_bets[action.player_name] = round_bets.get(action.player_name, 0) + action.amount
                    
                    for player_state in game_context.all_players:
                        formatted_name = format_player_name(player_state.name, player_state.id, self.id)
                        if player_state.name in round_bets:
                            print(f"  {formatted_name}: ${round_bets[player_state.name]}")
                        else:
                            print(f"  {formatted_name}: $0")
                    
                    print(f"Pot at end: ${betting_round.pot_after}\n")
            
            print("End of betting history\n")

            print(f"Your position info:")
            print(f"Position: {game_context.player_position.position_name}")
            print(f"Active players total: {game_context.player_position.total_active_players}")
            print(f"Number of active players, who already acted in this street: {game_context.player_position.active_players_before}")
            print(f"Players left to act after you: {game_context.player_position.active_players_after}")

            # === CURRENT STREET ACTIONS ===
            print("=== CURRENT STREET ACTIONS ===")
            if game_context.actions_this_round:
                print("Actions this street:")
                for action in game_context.actions_this_round:
                    formatted_name = format_player_name(action.player_name, action.player_id, self.id)
                    if action.action == 'fold':
                        print(f"  {formatted_name} folds")
                    elif action.action == 'check':
                        print(f"  {formatted_name} checks")
                    elif action.action == 'call':
                        print(f"  {formatted_name} calls ${action.amount}")
                    elif action.action == 'raise':
                        print(f"  {formatted_name} raises to ${action.current_bet_after} (${action.amount})")
                    elif action.action == 'all_in':
                        print(f"  {formatted_name} goes all-in for ${action.amount}")
                    elif action.action == 'pay_sb':
                        print(f"  {formatted_name} posts small blind ${action.amount}")
                    elif action.action == 'pay_bb':
                        print(f"  {formatted_name} posts big blind ${action.amount}")
                    else:
                        print(f"  {formatted_name}: {action.action} ${action.amount}")
                
                # Total bet this street for each player
                street_name = game_context.phase.value.replace('_', ' ').title()
                print(f"\nTotal bet this street ({street_name}) for each player:")
                current_round_bets = {}
                for action in game_context.actions_this_round:
                    if action.action in ['raise', 'call', 'pay_sb', 'pay_bb']:
                        current_round_bets[action.player_name] = current_round_bets.get(action.player_name, 0) + action.amount
                
                # Find current player's position in the list
                current_player_idx = -1
                for i, player_state in enumerate(game_context.all_players):
                    if player_state.name == self.name:
                        current_player_idx = i
                        break
                
                # Show players starting with the next one in betting order
                if current_player_idx >= 0:
                    for i in range(len(game_context.all_players)):
                        player_idx = (current_player_idx + 1 + i) % len(game_context.all_players)
                        player_state = game_context.all_players[player_idx]
                        bet_amount = current_round_bets.get(player_state.name, 0)
                        formatted_name = format_player_name(player_state.name, player_state.id, self.id)
                        print(f"  {formatted_name}: ${bet_amount}")
            else:
                print("No actions this round yet")
            print('End of current round actions\n')

            # === STRATEGIC INFORMATION ===
            print("=== STRATEGIC INFORMATION ===")
            print(f"Amount to call: ${game_context.get_amount_to_call()}")
            print(f"Can check: {game_context.can_check()}")
            print(f"Minimum bet: ${game_context.get_min_bet_amount()}")
            print(f"Effective stack: ${game_context.get_effective_stack()}")
            if game_context.pot > 0:
                print(f"Stack-to-Pot Ratio (SPR): {game_context.get_stack_to_pot_ratio():.1f}")
            else:
                print(f"Stack-to-Pot Ratio (SPR): ∞ (no pot yet)")
            
            # Current stacks for all players
            print("\nCurrent stacks for all players:")
            for player_state in game_context.all_players:
                if player_state.is_active:
                    formatted_name = format_player_name(player_state.name, player_state.id, self.id)
                    print(f"  {formatted_name}: ${player_state.chips}")
            print()

            # Better position description
            position_in_order = game_context.player_position.position_in_betting_order + 1
            total_players = game_context.player_position.total_active_players
            if position_in_order == total_players:
                position_desc = f"Position this street: last to act ({position_in_order} of {total_players})"
            elif position_in_order == 1:
                position_desc = f"Position this street: first to act ({position_in_order} of {total_players})"
            else:
                position_desc = f"Position this street: {position_in_order} of {total_players}"
            print(position_desc)
            print()

            # === BETTING ORDER THIS STREET ===
            print("=== BETTING ORDER THIS STREET ===")
            
            # Build a map of player actions this round
            player_actions = {}
            for action in game_context.actions_this_round:
                # Only track the most recent action for each player
                player_actions[action.player_name] = action.action
            
            # Get ALL players who were in the hand (including folded ones)
            # We need to show the complete betting order with action status
            all_hand_players = game_context.all_players
            
            # Create betting order based on game phase
            def get_betting_order_for_street(phase, all_players):
                """Get correct betting order based on game phase"""
                if phase == 'pre_flop':
                    # Pre-flop: start after BB (UTG first)
                    bb_player = None
                    for player in all_players:
                        if player.position_name == 'BB':
                            bb_player = player
                            break
                    
                    if bb_player:
                        # Sort all players by ID to get seat order
                        all_by_seat = sorted(all_players, key=lambda p: p.id)
                        bb_index = next(i for i, p in enumerate(all_by_seat) if p.name == bb_player.name)
                        
                        # Start with player after BB
                        betting_order = []
                        for i in range(len(all_by_seat)):
                            player_index = (bb_index + 1 + i) % len(all_by_seat)
                            betting_order.append(all_by_seat[player_index])
                        return betting_order
                    else:
                        return all_players
                else:
                    # Post-flop: start with SB
                    sb_player = None
                    for player in all_players:
                        if player.position_name == 'SB':
                            sb_player = player
                            break
                    
                    if sb_player:
                        # Sort all players by ID to get seat order
                        all_by_seat = sorted(all_players, key=lambda p: p.id)
                        sb_index = next(i for i, p in enumerate(all_by_seat) if p.name == sb_player.name)
                        
                        # Start with SB
                        betting_order = []
                        for i in range(len(all_by_seat)):
                            player_index = (sb_index + i) % len(all_by_seat)
                            betting_order.append(all_by_seat[player_index])
                        return betting_order
                    else:
                        return all_players
            
            betting_order_players = get_betting_order_for_street(game_context.phase.value, all_hand_players)
            
            # Build the betting order string
            order_parts = []
            for player_state in betting_order_players:
                if player_state.id == self.id:
                    # Current player (you, to act)
                    order_parts.append(f"{player_state.name} (you, to act)")
                elif player_state.name in player_actions:
                    # Player has acted
                    action_name = player_actions[player_state.name]
                    if action_name == 'pay_sb':
                        action_display = 'small blind'
                    elif action_name == 'pay_bb':
                        action_display = 'big blind'
                    else:
                        action_display = action_name
                    order_parts.append(f"{player_state.name} (acted: {action_display})")
                else:
                    # Player hasn't acted yet (or is folded from previous street)
                    if player_state.is_folded:
                        order_parts.append(f"{player_state.name} (folded)")
                    else:
                        order_parts.append(f"{player_state.name}")
            
            if order_parts:
                order_string = " → ".join(order_parts)
                print(f"Order this street: {order_string}")
            else:
                print("Order this street: No players")
            print()

            # Call parent decision
            # action, amount = super().decide_action(game_context)
            available_actions = [PlayerActionType.FOLD]
            weights = [0.1]
            if self.chips > 0:
                available_actions.append(PlayerActionType.ALL_IN)
                weights.append(0.1)

            if game_context.can_check():
                available_actions.append(PlayerActionType.CHECK)
                weights.append(1)

            if game_context.can_call() and not game_context.can_check():
                available_actions.append(PlayerActionType.CALL)
                weights.append(1)

            if game_context.get_amount_to_call() + game_context.get_min_bet_amount() < self.chips:
                available_actions.append(PlayerActionType.RAISE)
                weights.append(0.1)

            action = random.choices(available_actions, weights=weights, k=1)[0]
            amount = 0
            if action in PlayerActionType.RAISE:
                amount = game_context.get_amount_to_call() + game_context.get_min_bet_amount()
            elif action in PlayerActionType.CALL:
                amount = game_context.get_amount_to_call()
            elif action in PlayerActionType.ALL_IN:
                amount = self.chips
            if action in [PlayerActionType.RAISE, PlayerActionType.CALL] and amount == self.chips:
                action = PlayerActionType.ALL_IN
            print(f"Decision: {action} ${amount}")
            return action, amount
    
    # Create small demo game
    engine = GameEngine(small_blind=2, big_blind=5, seed=126)
    
    players = [
        ContextDemoPlayer("Alice", 200),
        ContextDemoPlayer("Bob", 200),
        ContextDemoPlayer("Claude", 200),
    ]
    
    for player in players:
        engine.add_player(player)
    
    print("Playing one hand to demonstrate GameContext...")
    engine.play_hand()
    print(engine.get_hand_history_manager().reconstruct_hand_narrative(1))

def demonstrate_logging_system():
    """Demonstrate the comprehensive logging and analysis system"""
    print("\n" + "=" * 60)
    print("LOGGING & ANALYSIS SYSTEM DEMONSTRATION")
    print("=" * 60)
    
    # Create game engine with logging
    engine = GameEngine(small_blind=5, big_blind=10, seed=42)
    
    # Add players
    players = [
        DummyPlayer("Alice", 500),
        DummyPlayer("Bob", 500),
        DummyPlayer("Charlie", 500)
    ]
    
    for player in players:
        engine.add_player(player)
    
    print("Playing hands with full logging enabled...")
    
    # Play several hands to generate data
    for hand_num in range(1, 4):
        print(f"\nPlaying Hand {hand_num}...")
        engine.play_hand()
    
    # Create hand analyzer
    analyzer = HandAnalyzer(engine.get_hand_history_manager())
    
    print("\n" + "=" * 60)
    print("POST-HAND ANALYSIS EXAMPLES")
    print("=" * 60)
    
    # Demonstrate different analysis levels
    print("\n1. BASIC ANALYSIS (Hand 1):")
    analyzer.display_hand_analysis(1, LogLevel.BASIC)
    
    print("\n2. DETAILED ANALYSIS (Hand 2):")
    analyzer.display_hand_analysis(2, LogLevel.DETAILED)
    
    print("\n3. STRATEGIC ANALYSIS (Hand 3):")
    analyzer.display_hand_analysis(3, LogLevel.STRATEGIC)
    
    # Session summary
    analyzer.display_session_summary()
    
    # Demonstrate hand narrative
    print("\n" + "=" * 60)
    print("HAND NARRATIVE EXAMPLE")
    print("=" * 60)
    engine.display_hand_summary(1)
    
    # Player statistics
    print("\n" + "=" * 60)
    print("PLAYER STATISTICS")
    print("=" * 60)
    for player in players:
        stats = engine.get_player_statistics(player.name)
        if stats:
            print(f"\n{player.name} Statistics:")
            print(f"  Total hands: {stats.get('total_hands', 0)}")
            print(f"  Net change: ${stats.get('total_net_change', 0)}")
            print(f"  Win rate: {stats.get('win_rate', 0):.1%}")
            print(f"  Action counts: {stats.get('action_counts', {})}")
    
    # Export capabilities
    print("\n" + "=" * 60)
    print("EXPORT CAPABILITIES")
    print("=" * 60)
    
    # Export hand history
    engine.export_hand_history("poker_session.json")
    
    # Export detailed analysis
    analyzer.export_analysis(1, "hand_1_analysis.json")
    
    print("Exported files:")
    print("  - poker_session.json (complete hand history)")
    print("  - hand_1_analysis.json (detailed hand analysis)")

if __name__ == "__main__":
    # main()
    demonstrate_game_context()
    # demonstrate_logging_system()
