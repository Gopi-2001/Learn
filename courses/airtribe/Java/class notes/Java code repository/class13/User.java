package class13;

/**
 * A user in the expense-tracker — immutable value object.
 * equals/hashCode keyed on userId so Users work correctly as Map keys.
 *
 * User
 * Group
 * Expense
 * ExpenseManager - Singleton (all users, groups will be created)
 */
public class User {

    private final String userId;
    private final String name;
    private final String email;

    public User(String userId, String name, String email) {
        requireNonBlank(userId, "userId");
        requireNonBlank(name,   "name");
        requireNonBlank(email,  "email");
        this.userId = userId;
        this.name   = name;
        this.email  = email;
    }

    private static void requireNonBlank(String value, String field) {
        if (value == null || value.trim().isEmpty()) {
            throw new IllegalArgumentException(field + " must be non-null and non-blank");
        }
    }

    public String getUserId() { return userId; }
    public String getName()   { return name; }
    public String getEmail()  { return email; }

    @Override
    public boolean equals(Object obj) {
        if (this == obj) return true;
        if (!(obj instanceof User)) return false;
        return userId.equals(((User) obj).userId);
    }

    @Override
    public int hashCode() { return userId.hashCode(); }

    @Override
    public String toString() { return name; }
}
