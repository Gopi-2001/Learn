package class13;

/**
 * OBSERVER — Email notification channel.
 * Sends a one-line email summary when an expense is recorded.
 */
public class EmailNotificationObserver implements GroupObserver {

    @Override
    public void onExpenseAdded(Group group, Expense expense) {
        System.out.printf("[EMAIL] To group '%s': %s paid Rs.%.0f for '%s' (split: %s)%n",
                group.getName(),
                expense.getPaidBy().getName(),
                expense.getAmount(),
                expense.getDescription(),
                expense.getShares().size() + " members");
    }
}
