package class13;

/**
 * OBSERVER PATTERN — Observer interface.
 *
 * Implemented by anything that wants to react when a new expense is added to
 * a Group.  Group never references concrete observer classes.  (DIP, OCP)
 */
public interface GroupObserver {
    void onExpenseAdded(Group group, Expense expense);
}
