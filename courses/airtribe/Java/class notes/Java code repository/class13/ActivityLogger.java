package class13;

/**
 * OBSERVER — Activity log / audit trail.
 * Logs a raw record of every expense for audit purposes.
 */
public class ActivityLogger implements GroupObserver {

    @Override
    public void onExpenseAdded(Group group, Expense expense) {
        System.out.printf("[LOG]   %s | group='%s' | amount=Rs.%.2f | payer='%s'%n",
                expense.getExpenseId(), group.getName(),
                expense.getAmount(), expense.getPaidBy().getName());
    }
}
