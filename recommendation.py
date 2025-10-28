"""
Recommendation algorithm for subscription management.
Calculates value efficiency and suggests which subscriptions to keep or cancel.
"""

from typing import List, Dict, Any, Tuple


class SubscriptionRecommender:
    """Recommends which subscriptions to keep based on budget and value."""

    @staticmethod
    def calculate_monthly_cost(subscription: Dict[str, Any]) -> float:
        """
        Calculate the effective monthly cost of a subscription.
        Takes into account plan type and shared plans.
        """
        cost = subscription['cost']

        # Convert annual to monthly
        if subscription['plan_type'] == 'annual':
            cost = cost / 12

        # Adjust for shared plans
        if subscription.get('shared_plan', False) and subscription.get('shared_users', 1) > 1:
            cost = cost / subscription['shared_users']

        return round(cost, 2)

    @staticmethod
    def calculate_value_efficiency(subscription: Dict[str, Any]) -> float:
        """
        Calculate value efficiency score.
        Higher score = better value for money.
        Formula: value_rating / monthly_cost
        """
        monthly_cost = SubscriptionRecommender.calculate_monthly_cost(subscription)

        if monthly_cost == 0:
            return float('inf')

        value_rating = subscription['value_rating']
        efficiency = value_rating / monthly_cost

        return round(efficiency, 4)

    @staticmethod
    def rank_subscriptions(subscriptions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Rank subscriptions by value efficiency (highest to lowest).
        Adds calculated fields to each subscription.
        """
        enriched_subscriptions = []

        for sub in subscriptions:
            sub_copy = sub.copy()
            sub_copy['monthly_cost'] = SubscriptionRecommender.calculate_monthly_cost(sub)
            sub_copy['value_efficiency'] = SubscriptionRecommender.calculate_value_efficiency(sub)
            enriched_subscriptions.append(sub_copy)

        # Sort by value efficiency (descending)
        enriched_subscriptions.sort(key=lambda x: x['value_efficiency'], reverse=True)

        return enriched_subscriptions

    @staticmethod
    def generate_recommendations(subscriptions: List[Dict[str, Any]],
                                 monthly_budget: float) -> Dict[str, Any]:
        """
        Generate recommendations on which subscriptions to keep or cancel.

        Returns:
            Dictionary containing:
            - ranked_subscriptions: All subs with calculated metrics
            - keep: Subscriptions that fit within budget
            - cancel: Subscriptions that should be cancelled
            - total_cost: Current total monthly cost
            - budget_remaining: Budget remaining after 'keep' subscriptions
            - over_budget: Whether current spending exceeds budget
        """
        if not subscriptions:
            return {
                'ranked_subscriptions': [],
                'keep': [],
                'cancel': [],
                'total_cost': 0.0,
                'budget_remaining': monthly_budget,
                'over_budget': False
            }

        # Rank subscriptions by value efficiency
        ranked = SubscriptionRecommender.rank_subscriptions(subscriptions)

        # Calculate total current cost
        total_cost = sum(sub['monthly_cost'] for sub in ranked)

        # Determine which to keep within budget
        keep = []
        cancel = []
        running_total = 0.0

        for sub in ranked:
            if running_total + sub['monthly_cost'] <= monthly_budget:
                keep.append(sub)
                running_total += sub['monthly_cost']
            else:
                cancel.append(sub)

        budget_remaining = monthly_budget - running_total

        return {
            'ranked_subscriptions': ranked,
            'keep': keep,
            'cancel': cancel,
            'total_cost': round(total_cost, 2),
            'budget_remaining': round(budget_remaining, 2),
            'over_budget': total_cost > monthly_budget
        }

    @staticmethod
    def suggest_annual_savings(subscriptions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Identify subscriptions where switching to annual plan could save money.
        Assumes typical annual discount of 15-20%.
        """
        suggestions = []

        for sub in subscriptions:
            if sub['plan_type'] == 'monthly':
                monthly_cost = SubscriptionRecommender.calculate_monthly_cost(sub)
                annual_cost = monthly_cost * 12

                # Estimate 17.5% savings with annual plan
                estimated_annual_price = annual_cost * 0.825
                estimated_monthly_savings = monthly_cost - (estimated_annual_price / 12)

                if estimated_monthly_savings > 0:
                    suggestions.append({
                        'subscription': sub['name'],
                        'current_monthly': round(monthly_cost, 2),
                        'estimated_annual_price': round(estimated_annual_price, 2),
                        'estimated_monthly_savings': round(estimated_monthly_savings, 2),
                        'estimated_annual_savings': round(estimated_monthly_savings * 12, 2)
                    })

        # Sort by highest savings first
        suggestions.sort(key=lambda x: x['estimated_annual_savings'], reverse=True)

        return suggestions

    @staticmethod
    def calculate_budget_adjustment(subscriptions: List[Dict[str, Any]],
                                   current_budget: float,
                                   target_subscriptions: List[str]) -> float:
        """
        Calculate required budget to keep specific subscriptions.

        Args:
            subscriptions: All user subscriptions
            current_budget: Current monthly budget
            target_subscriptions: List of subscription names user wants to keep

        Returns:
            Recommended budget amount
        """
        ranked = SubscriptionRecommender.rank_subscriptions(subscriptions)

        # Filter to target subscriptions
        targets = [sub for sub in ranked if sub['name'] in target_subscriptions]

        # Calculate total cost of target subscriptions
        total_cost = sum(sub['monthly_cost'] for sub in targets)

        return round(total_cost, 2)
