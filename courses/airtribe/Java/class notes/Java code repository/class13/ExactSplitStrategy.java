package class13;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * STRATEGY — Exact split.
 * The payer specifies each member's exact share in rupees.
 * Shares must sum to the total amount (±0.01 tolerance for rounding).
 */
public class ExactSplitStrategy implements SplitStrategy {

    private final Map<User, Double> exactShares;

    public ExactSplitStrategy(Map<User, Double> exactShares) {
        if (exactShares == null || exactShares.isEmpty())
            throw new IllegalArgumentException("exactShares must not be null or empty");
        this.exactShares = exactShares;
    }

    @Override
    public Map<User, Double> calculateShares(double amount, List<User> members) {
        double total = exactShares.values().stream().mapToDouble(Double::doubleValue).sum();
        if (Math.abs(total - amount) > 0.01) {
            throw new IllegalArgumentException(
                    "Exact shares must sum to total. Expected Rs." + amount + ", got Rs." + total);
        }
        return new LinkedHashMap<>(exactShares);
    }
}
