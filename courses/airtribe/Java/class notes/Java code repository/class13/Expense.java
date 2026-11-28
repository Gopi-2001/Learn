package class13;

import java.util.Map;

/**
 * A recorded expense.  Immutable after construction.
 *
 * {@code shares} is pre-computed by the SplitStrategy at creation time and
 * stored here so balance queries are cheap O(1) per expense, not O(n).
 */
public class Expense {

    private final String              expenseId;
    private final String              description;
    private final double              amount;
    private final User                paidBy;
    private final Map<User, Double>   shares;   // user -> amount they owe

    public Expense(String expenseId, String description,
                   double amount, User paidBy, Map<User, Double> shares) {
        if (expenseId == null || expenseId.trim().isEmpty())
            throw new IllegalArgumentException("expenseId must be non-null and non-blank");
        if (description == null || description.trim().isEmpty())
            throw new IllegalArgumentException("description must be non-null and non-blank");
        if (amount <= 0)
            throw new IllegalArgumentException("amount must be > 0, got " + amount);
        if (paidBy == null)
            throw new IllegalArgumentException("paidBy must not be null");
        if (shares == null || shares.isEmpty())
            throw new IllegalArgumentException("shares must not be null or empty");

        this.expenseId   = expenseId;
        this.description = description;
        this.amount      = amount;
        this.paidBy      = paidBy;
        this.shares      = shares;
    }

    public String            getExpenseId()   { return expenseId; }
    public String            getDescription() { return description; }
    public double            getAmount()      { return amount; }
    public User              getPaidBy()      { return paidBy; }
    public Map<User, Double> getShares()      { return shares; }

    @Override
    public String toString() {
        return String.format("[%s] %s paid Rs.%.0f for '%s'",
                expenseId, paidBy.getName(), amount, description);
    }
}
