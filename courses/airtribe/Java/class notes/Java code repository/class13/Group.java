package class13;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * OBSERVER PATTERN — Subject.
 *
 * Group is the Subject: it owns a list of observers and fires
 * onExpenseAdded() whenever a new expense is recorded.
 *
 * Group has NO knowledge of concrete observer classes. (DIP)
 * Registering a new notification channel = one addObserver() call. (OCP)
 * user - id, email,
 * groupp - list users
 */
public class Group {

    private final String        groupId;
    private final String        name;
    private final List<User>    members  = new ArrayList<>();
    private final List<Expense> expenses = new ArrayList<>();
    private final List<GroupObserver> observers = new ArrayList<>();

    public Group(String groupId, String name) {
        if (groupId == null || groupId.trim().isEmpty())
            throw new IllegalArgumentException("groupId must be non-null and non-blank");
        if (name == null || name.trim().isEmpty())
            throw new IllegalArgumentException("group name must be non-null and non-blank");
        this.groupId = groupId;
        this.name    = name;
    }

    // ── Membership ──────────────────────────────────────────────────────────
    public void addMember(User user) {
        if (user == null) throw new IllegalArgumentException("user must not be null");
        if (!members.contains(user)) members.add(user);
    }

    public boolean hasMember(User user) {
        return user != null && members.contains(user);
    }

    // ── Observer registration ────────────────────────────────────────────────
    public void addObserver(GroupObserver observer) {
        if (observer == null) throw new IllegalArgumentException("observer must not be null");
        observers.add(observer);
    }

    public void removeObserver(GroupObserver observer) {
        observers.remove(observer);
    }

    // ── Expense recording — fires notifications ──────────────────────────────
    public void addExpense(Expense expense) {
        if (expense == null) throw new IllegalArgumentException("expense must not be null");
        expenses.add(expense);
        notifyObservers(expense);
    }

    private void notifyObservers(Expense expense) {
        for (GroupObserver obs : observers) {
            obs.onExpenseAdded(this, expense);
        }
    }

    // ── Getters ─────────────────────────────────────────────────────────────
    public String        getGroupId()  { return groupId; }
    public String        getName()     { return name; }
    public List<User>    getMembers()  { return Collections.unmodifiableList(members); }
    public List<Expense> getExpenses() { return Collections.unmodifiableList(expenses); }
}
