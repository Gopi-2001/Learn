package class13;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * SINGLETON PATTERN — the single source of truth for creating domain objects.
 *
 * Only one ExpenseManager can exist; getInstance() always returns the same one.
 * It also acts as a FACTORY for User, Group, and Expense, so callers never
 * call `new Expense(...)` directly.
 */
public class ExpenseManager {

    private static ExpenseManager instance;

    private final Map<String, User>  users  = new LinkedHashMap<>();
    private final Map<String, Group> groups = new LinkedHashMap<>();

    private int userCounter    = 1;
    private int groupCounter   = 1;
    private int expenseCounter = 1;

    private ExpenseManager() {}

    public static synchronized ExpenseManager getInstance() {
        if (instance == null) {
            instance = new ExpenseManager();
        }
        return instance;
    }

    // ── User factory ─────────────────────────────────────────────────────────
    public User createUser(String name, String email) {
        // User constructor enforces non-blank name/email.
        String id = "USR" + String.format("%03d", userCounter++);
        User user = new User(id, name, email);
        users.put(id, user);
        return user;
    }

    // ── Group factory ─────────────────────────────────────────────────────────
    public Group createGroup(String name) {
        // Group constructor enforces non-blank name.
        String id = "GRP" + String.format("%03d", groupCounter++);
        Group group = new Group(id, name);
        groups.put(id, group);
        return group;
    }

    // ── Expense factory — uses Strategy to compute shares ────────────────────
    public Expense addExpense(Group group, String description,
                              double amount, User paidBy,
                              SplitStrategy strategy) {
        // Cross-object validations that no individual class can do alone:
        if (group == null)
            throw new IllegalArgumentException("group must not be null");
        if (strategy == null)
            throw new IllegalArgumentException("strategy must not be null");
        if (paidBy == null)
            throw new IllegalArgumentException("paidBy must not be null");
        if (group.getMembers().isEmpty())
            throw new IllegalArgumentException(
                    "group '" + group.getName() + "' has no members; add members before recording an expense");
        if (!group.hasMember(paidBy))
            throw new IllegalArgumentException(
                    "payer '" + paidBy.getName() + "' is not a member of group '" + group.getName() + "'");

        String id = "EXP" + String.format("%03d", expenseCounter++);
        Map<User, Double> shares = strategy.calculateShares(amount, group.getMembers());
        // Expense constructor enforces amount > 0 + non-blank description.
        Expense expense = new Expense(id, description, amount, paidBy, shares);
        group.addExpense(expense);   // Group notifies its observers
        return expense;
    }
}
