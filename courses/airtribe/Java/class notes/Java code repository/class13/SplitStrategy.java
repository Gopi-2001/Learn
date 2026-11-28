package class13;

import java.util.List;
import java.util.Map;

/**
 * STRATEGY PATTERN — Component interface.
 *
 * Each concrete strategy encapsulates ONE splitting algorithm.
 * ExpenseManager always talks to this interface, never to a concrete class.
 * Adding a new split type = one new class, nothing else changes.  (OCP)
 */
public interface SplitStrategy {

    /**
     * Given the total amount and the group's member list, return a map of
     * how much each member owes.  Shares must sum to {@code amount}.
     */
    Map<User, Double> calculateShares(double amount, List<User> members);
}
