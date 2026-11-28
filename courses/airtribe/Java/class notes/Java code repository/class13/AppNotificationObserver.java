package class13;

import java.util.Map;

/**
 * OBSERVER — App notification channel.
 * Shows an in-app alert listing each non-paying member's share.
 */
public class AppNotificationObserver implements GroupObserver {

    @Override
    public void onExpenseAdded(Group group, Expense expense) {
        System.out.printf("[APP]   %-10s — %s paid Rs.%.0f for '%s'%n",
                group.getName(), expense.getPaidBy().getName(),
                expense.getAmount(), expense.getDescription());
        for (Map.Entry<User, Double> entry : expense.getShares().entrySet()) {
            if (!entry.getKey().equals(expense.getPaidBy())) {
                System.out.printf("[APP]              → %s owes Rs.%.2f%n",
                        entry.getKey().getName(), entry.getValue());
            }
        }
    }
}
