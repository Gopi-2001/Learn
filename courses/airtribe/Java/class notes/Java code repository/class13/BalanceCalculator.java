package class13;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Computes and prints the NET BALANCE for each member of a group.
 *
 *   Positive balance → the group owes this member money (they overpaid).
 *   Negative balance → this member owes money (they underpaid).
 *
 * Algorithm (per expense):
 *   1. Add the full amount to the payer's balance (they fronted the cash).
 *   2. Subtract each member's share from their balance (everyone owes their portion).
 */
public class BalanceCalculator {

    public Map<User, Double> calculate(Group group) {
        Map<User, Double> balances = new LinkedHashMap<>();
        for (User member : group.getMembers()) {
            balances.put(member, 0.0);
        }
        for (Expense expense : group.getExpenses()) {
            balances.merge(expense.getPaidBy(), expense.getAmount(), Double::sum);
            for (Map.Entry<User, Double> entry : expense.getShares().entrySet()) {
                balances.merge(entry.getKey(), -entry.getValue(), Double::sum);
            }
        }
        return balances;
    }

    public void printBalances(Group group) {
        Map<User, Double> balances = calculate(group);
        System.out.println();
        System.out.println("  ┌── Balance: " + group.getName() + " " + "─".repeat(35));
        for (Map.Entry<User, Double> entry : balances.entrySet()) {
            double b = entry.getValue();
            String verdict = (Math.abs(b) < 0.01) ? "settled up"
                           : (b > 0) ? String.format("gets back Rs.%.2f", b)
                                     : String.format("owes       Rs.%.2f", -b);
            System.out.printf("  │  %-10s  %s%n", entry.getKey().getName(), verdict);
        }
        System.out.println("  └" + "─".repeat(48));
    }
}
