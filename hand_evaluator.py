from typing import List, Tuple, Dict
from collections import Counter
from card import Card, Rank
from players.base_player import Player

class HandRank:
    HIGH_CARD = 1
    PAIR = 2
    TWO_PAIR = 3
    THREE_OF_A_KIND = 4
    STRAIGHT = 5
    FLUSH = 6
    FULL_HOUSE = 7
    FOUR_OF_A_KIND = 8
    STRAIGHT_FLUSH = 9
    ROYAL_FLUSH = 10

class HandEvaluator:
    @staticmethod
    def evaluate_hand(hole_cards: List[Card], community_cards: List[Card]) -> Tuple[int, List[int]]:
        """
        Evaluate the best 5-card hand from 7 cards (2 hole + 5 community)
        Returns (hand_rank, tiebreaker_values)
        """
        all_cards = hole_cards + community_cards
        
        # Generate all possible 5-card combinations
        from itertools import combinations
        best_rank = 0
        best_tiebreakers = []
        
        for five_cards in combinations(all_cards, 5):
            rank, tiebreakers = HandEvaluator._evaluate_five_cards(list(five_cards))
            if rank > best_rank or (rank == best_rank and tiebreakers > best_tiebreakers):
                best_rank = rank
                best_tiebreakers = tiebreakers
        
        return best_rank, best_tiebreakers
    
    @staticmethod
    def _evaluate_five_cards(cards: List[Card]) -> Tuple[int, List[int]]:
        """Evaluate exactly 5 cards and return rank and tiebreakers"""
        ranks = [card.rank.rank_value for card in cards]
        suits = [card.suit for card in cards]
        
        rank_counts = Counter(ranks)
        sorted_ranks = sorted(ranks, reverse=True)
        
        # Check for flush
        is_flush = len(set(suits)) == 1
        
        # Check for straight
        is_straight = HandEvaluator._is_straight(sorted_ranks)
        
        # Special case for A-2-3-4-5 straight (wheel)
        if sorted_ranks == [14, 5, 4, 3, 2]:
            is_straight = True
            sorted_ranks = [5, 4, 3, 2, 1]  # Ace low
        
        # Determine hand rank
        counts = sorted(rank_counts.values(), reverse=True)
        
        if is_straight and is_flush:
            if sorted_ranks[0] == 14:  # Ace high straight flush
                return HandRank.ROYAL_FLUSH, [14]
            else:
                return HandRank.STRAIGHT_FLUSH, [sorted_ranks[0]]
        
        if counts == [4, 1]:  # Four of a kind
            four_kind = [rank for rank, count in rank_counts.items() if count == 4][0]
            kicker = [rank for rank, count in rank_counts.items() if count == 1][0]
            return HandRank.FOUR_OF_A_KIND, [four_kind, kicker]
        
        if counts == [3, 2]:  # Full house
            three_kind = [rank for rank, count in rank_counts.items() if count == 3][0]
            pair = [rank for rank, count in rank_counts.items() if count == 2][0]
            return HandRank.FULL_HOUSE, [three_kind, pair]
        
        if is_flush:
            return HandRank.FLUSH, sorted_ranks
        
        if is_straight:
            return HandRank.STRAIGHT, [sorted_ranks[0]]
        
        if counts == [3, 1, 1]:  # Three of a kind
            three_kind = [rank for rank, count in rank_counts.items() if count == 3][0]
            kickers = sorted([rank for rank, count in rank_counts.items() if count == 1], reverse=True)
            return HandRank.THREE_OF_A_KIND, [three_kind] + kickers
        
        if counts == [2, 2, 1]:  # Two pair
            pairs = sorted([rank for rank, count in rank_counts.items() if count == 2], reverse=True)
            kicker = [rank for rank, count in rank_counts.items() if count == 1][0]
            return HandRank.TWO_PAIR, pairs + [kicker]
        
        if counts == [2, 1, 1, 1]:  # One pair
            pair = [rank for rank, count in rank_counts.items() if count == 2][0]
            kickers = sorted([rank for rank, count in rank_counts.items() if count == 1], reverse=True)
            return HandRank.PAIR, [pair] + kickers
        
        # High card
        return HandRank.HIGH_CARD, sorted_ranks
    
    @staticmethod
    def _is_straight(ranks: List[int]) -> bool:
        """Check if ranks form a straight"""
        sorted_ranks = sorted(set(ranks))
        if len(sorted_ranks) != 5:
            return False
        
        # Check normal straight
        for i in range(1, 5):
            if sorted_ranks[i] != sorted_ranks[i-1] + 1:
                return False
        return True
    
    @staticmethod
    def get_hand_name(hand_rank: int) -> str:
        """Get human-readable name for hand rank"""
        names = {
            HandRank.HIGH_CARD: "High Card",
            HandRank.PAIR: "Pair",
            HandRank.TWO_PAIR: "Two Pair",
            HandRank.THREE_OF_A_KIND: "Three of a Kind",
            HandRank.STRAIGHT: "Straight",
            HandRank.FLUSH: "Flush",
            HandRank.FULL_HOUSE: "Full House",
            HandRank.FOUR_OF_A_KIND: "Four of a Kind",
            HandRank.STRAIGHT_FLUSH: "Straight Flush",
            HandRank.ROYAL_FLUSH: "Royal Flush"
        }
        return names.get(hand_rank, "Unknown")
    
    @staticmethod
    def get_detailed_hand_name(hand_rank: int, tiebreakers: List[int]) -> str:
        """Get detailed human-readable name for hand rank with specific cards"""
        
        def rank_to_name(rank_value: int) -> str:
            """Convert rank value to readable name"""
            rank_names = {
                2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8", 9: "9", 10: "T",
                11: "J", 12: "Q", 13: "K", 14: "A"
            }
            return rank_names.get(rank_value, str(rank_value))
        
        if hand_rank == HandRank.HIGH_CARD:
            high_card = rank_to_name(tiebreakers[0])
            return f"High Card ({high_card} high)"
        
        elif hand_rank == HandRank.PAIR:
            pair_rank = rank_to_name(tiebreakers[0])
            return f"Pair of {pair_rank}s"
        
        elif hand_rank == HandRank.TWO_PAIR:
            high_pair = rank_to_name(tiebreakers[0])
            low_pair = rank_to_name(tiebreakers[1])
            return f"Two Pair ({high_pair}s and {low_pair}s)"
        
        elif hand_rank == HandRank.THREE_OF_A_KIND:
            trips_rank = rank_to_name(tiebreakers[0])
            return f"Three of a Kind ({trips_rank}s)"
        
        elif hand_rank == HandRank.STRAIGHT:
            high_card = rank_to_name(tiebreakers[0])
            if tiebreakers[0] == 5:  # Wheel straight (A-2-3-4-5)
                return "Straight (5 high, wheel)"
            else:
                return f"Straight ({high_card} high)"
        
        elif hand_rank == HandRank.FLUSH:
            high_card = rank_to_name(tiebreakers[0])
            return f"Flush ({high_card} high)"
        
        elif hand_rank == HandRank.FULL_HOUSE:
            trips_rank = rank_to_name(tiebreakers[0])
            pair_rank = rank_to_name(tiebreakers[1])
            return f"Full House ({trips_rank}s full of {pair_rank}s)"
        
        elif hand_rank == HandRank.FOUR_OF_A_KIND:
            quads_rank = rank_to_name(tiebreakers[0])
            return f"Four of a Kind ({quads_rank}s)"
        
        elif hand_rank == HandRank.STRAIGHT_FLUSH:
            high_card = rank_to_name(tiebreakers[0])
            if tiebreakers[0] == 5:  # Wheel straight flush
                return "Straight Flush (5 high, steel wheel)"
            else:
                return f"Straight Flush ({high_card} high)"
        
        elif hand_rank == HandRank.ROYAL_FLUSH:
            return "Royal Flush"
        
        else:
            return "Unknown Hand"
    
    @staticmethod
    def determine_winners(players: List[Player], community_cards: List[Card]) -> List[Player]:
        """Determine the winner(s) from active players"""
        active_players = [p for p in players if not p.is_folded and p.is_active]
        
        if len(active_players) == 1:
            return active_players
        
        player_hands = []
        for player in active_players:
            hand_rank, tiebreakers = HandEvaluator.evaluate_hand(player.hole_cards, community_cards)
            player_hands.append((player, hand_rank, tiebreakers))
        
        # Sort by hand rank (descending), then by tiebreakers (descending)
        player_hands.sort(key=lambda x: (x[1], x[2]), reverse=True)
        
        # Find all players with the best hand
        best_rank = player_hands[0][1]
        best_tiebreakers = player_hands[0][2]
        
        winners = []
        for player, rank, tiebreakers in player_hands:
            if rank == best_rank and tiebreakers == best_tiebreakers:
                winners.append(player)
            else:
                break
        
        return winners
