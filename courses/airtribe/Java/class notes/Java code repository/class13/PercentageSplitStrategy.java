package class13;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * STRATEGY — Percentage split.
 * Each member's share is a percentage of the total (must sum to 100).
 */
public class PercentageSplitStrategy implements SplitStrategy {

    private final Map<User, Double> percentages;

    public PercentageSplitStrategy(Map<User, Double> percentages) {
        if (percentages == null || percentages.isEmpty())
            throw new IllegalArgumentException("percentages must not be null or empty");
        this.percentages = percentages;
    }

    @Override
    public Map<User, Double> calculateShares(double amount, List<User> members) {
        double totalPct = percentages.values().stream().mapToDouble(Double::doubleValue).sum();
        if (Math.abs(totalPct - 100.0) > 0.01) {
            throw new IllegalArgumentException(
                    "Percentages must sum to 100. Got: " + totalPct);
        }
        Map<User, Double> shares = new LinkedHashMap<>();
        for (Map.Entry<User, Double> entry : percentages.entrySet()) {
            double share = Math.round((amount * entry.getValue() / 100.0) * 100.0) / 100.0;
            shares.put(entry.getKey(), share);
        }
        return shares;
    }
}
